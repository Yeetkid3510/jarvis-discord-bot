"""Offline regression tests. Run with python -m unittest discover -s tests."""

import os
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

import discord


with (
    patch.dict(os.environ, DISCORD_TOKEN="test", GEMINI_API_KEY="test"),
    patch("discord.ext.commands.Bot.run"),
    patch("google.genai.Client"),
):
    import main


def interaction(guild, channel_id, user_id=11):
    return NS(
        guild=guild, channel_id=channel_id, user=NS(id=user_id),
        response=NS(
            is_done=Mock(return_value=False), defer=AsyncMock(), send_message=AsyncMock(),
            edit_message=AsyncMock(), send_modal=AsyncMock(),
        ),
        edit_original_response=AsyncMock(),
    )


def message(channel, number, text, parent=None):
    return NS(
        id=number, channel=channel, guild=channel.guild, clean_content=text, embeds=[],
        type=discord.MessageType.reply if parent else discord.MessageType.default,
        reference=NS(channel_id=channel.id, message_id=parent) if parent else None,
        author=NS(id=77, display_name="Taylor"), edited_at=None,
        jump_url=f"https://discord.com/channels/{channel.guild.id}/{channel.id}/{number}",
        reply=AsyncMock(return_value=NS(jump_url="https://discord.com/channels/1/2/90")),
    )


class FollowupTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.guild = NS(id=1, me=NS(id=12), get_channel_or_thread=Mock(), fetch_channel=AsyncMock())
        self.channel = Mock(spec=discord.TextChannel, id=2, guild=self.guild)
        self.channel.permissions_for.return_value = discord.Permissions.all()
        self.guild.get_channel_or_thread.return_value = self.channel
        self.event = interaction(self.guild, 2)
        self.target = message(self.channel, 7, "Can you elaborate?")
        self.channel.fetch_message.return_value = self.target
        self.ai = self.enterContext(patch.object(main, "ask_gemini", new_callable=AsyncMock))
        self.ai.return_value = "My reply"

    async def run_command(self, link="7", **options):
        await main.jarvis_followup.callback(self.event, link, **options)
        return self.event.edit_original_response.await_args.kwargs

    def test_command_registration(self):
        tree = main.bot.tree
        command = tree.get_command("jarvis_followup")
        self.assertTrue(command.guild_only)
        self.assertEqual([p.name for p in command.parameters if p.required], ["message_link"])
        self.assertIsNotNone(tree.get_command("Follow up with JARVIS", type=discord.AppCommandType.message))

    def test_links_and_ids(self):
        for link in ("7", self.target.jump_url, "<https://ptb.discord.com/channels/1/2/7?test=1>",
                     "https://discordapp.com/channels/1/2/7/", "https://canary.discord.com/channels/1/2/7"):
            self.assertEqual(main.followup_ids(self.event, link), (2, 7))
        for link in ("0", "https://notdiscord.com/channels/1/2/7", "discord.com/channels/@me/2/7",
                     "discord.com/channels/9/2/7", "discord.com/channels/1/2/7/more", "18446744073709551616"):
            with self.assertRaises(main.FollowupError):
                main.followup_ids(self.event, link)

    async def test_slash_posts_directly_and_disables_pings(self):
        self.ai.return_value = "@everyone <@123> <@&456>"
        result = await self.run_command(instruction="Give an example", style="Brief")
        self.event.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
        prompt = self.ai.await_args.args[0]
        self.assertIn("Give an example", prompt)
        self.assertIn("Brief", prompt)
        self.target.reply.assert_awaited_once()
        args, options = self.target.reply.await_args
        self.assertEqual(args, (self.ai.return_value,))
        self.assertFalse(options["mention_author"])
        self.assertEqual(options["allowed_mentions"].to_dict(), {"parse": []})
        self.assertIn("/2/90", result["content"])

    async def test_bounded_reply_chain_in_order(self):
        chain = {i: message(self.channel, i, f"item {i}", i-1) for i in range(1, 8)}
        self.channel.fetch_message.side_effect = chain.__getitem__
        await self.run_command()
        prompt = self.ai.await_args.args[0]
        self.assertEqual([call.args[0] for call in self.channel.fetch_message.await_args_list], [7, 6, 5, 4])
        self.assertLess(prompt.index("item 4"), prompt.index("item 6"))
        self.assertLess(prompt.index("item 6"), prompt.index("item 7"))
        self.assertNotIn("item 3", prompt)

    async def test_does_not_follow_cross_channel_references(self):
        self.target.type = discord.MessageType.reply
        self.target.reference = NS(channel_id=99, message_id=4)
        await self.run_command()
        self.channel.fetch_message.assert_awaited_once_with(7)

    async def test_embed_only_or_missing_text(self):
        self.target.clean_content = ""
        await self.run_command()
        self.ai.assert_not_awaited()
        self.target.embeds = [discord.Embed(title="Tournament", description="Friday")]
        await self.run_command()
        self.assertIn("Friday", self.ai.await_args.args[0])

    async def test_caller_cannot_use_bot_to_post_in_restricted_channel(self):
        self.event.channel_id = 15
        self.channel.permissions_for.return_value = discord.Permissions(read_messages=True, read_message_history=True)
        result = await self.run_command(self.target.jump_url)
        self.assertIn("You need", result["content"])
        self.channel.fetch_message.assert_not_awaited()
        self.ai.assert_not_awaited()

    async def test_private_thread_requires_membership(self):
        thread = Mock(spec=discord.Thread, id=2, guild=self.guild, archived=False, locked=False)
        thread.is_private.return_value = True
        thread.permissions_for.return_value = discord.Permissions(
            view_channel=True, read_message_history=True, send_messages_in_threads=True,
        )
        thread.fetch_member.side_effect = discord.NotFound(NS(status=404, reason="Unknown member"), "missing")
        self.guild.get_channel_or_thread.return_value = thread
        result = await self.run_command()
        self.assertIn("member", result["content"])
        thread.fetch_message.assert_not_awaited()
        self.ai.assert_not_awaited()

    async def test_preview_can_only_be_posted_once_by_requester(self):
        draft = (await self.run_command(preview=True))["view"]
        self.target.reply.assert_not_awaited()
        self.assertFalse(await draft.interaction_check(interaction(self.guild, 2, user_id=22)))
        click = interaction(self.guild, 2)
        self.assertTrue(await draft.interaction_check(click))
        await draft.post.callback(click)
        self.target.reply.assert_awaited_once()
        self.assertFalse(await draft.interaction_check(interaction(self.guild, 2)))

    async def test_preview_rechecks_permissions_and_edits(self):
        draft = (await self.run_command(preview=True))["view"]
        self.channel.permissions_for.return_value = discord.Permissions.none()
        await draft.post.callback(interaction(self.guild, 2))
        self.target.reply.assert_not_awaited()
        self.channel.permissions_for.return_value = discord.Permissions.all()
        draft = (await self.run_command(preview=True))["view"]
        edited = message(self.channel, 7, "Something different")
        self.channel.fetch_message.return_value = edited
        await draft.post.callback(interaction(self.guild, 2))
        self.target.reply.assert_not_awaited()
        edited.reply.assert_not_awaited()

    async def test_message_menu_generates_private_draft_and_supports_regeneration(self):
        await main.followup_from_message.callback(self.event, self.target)
        modal = self.event.response.send_modal.await_args.args[0]
        self.assertTrue(modal.to_dict()["components"])
        submitted = interaction(self.guild, 2)
        await modal.on_submit(submitted)
        draft = submitted.edit_original_response.await_args.kwargs["view"]
        self.ai.return_value = "New draft"
        click = interaction(self.guild, 2)
        click.response.is_done.return_value = True
        await draft.regenerate.callback(click)
        new = click.edit_original_response.await_args.kwargs
        self.assertIn("New draft", new["content"])
        self.assertTrue(draft.is_finished())
        await new["view"].cancel.callback(interaction(self.guild, 2))
        self.target.reply.assert_not_awaited()

    async def test_long_draft_can_be_reviewed_and_posted_in_full(self):
        self.ai.return_value = "A" * 1800 + "B" * 60
        result = await self.run_command(preview=True)
        self.assertLessEqual(len(result["content"]), 2000)
        draft = result["view"]
        click = interaction(self.guild, 2)
        await draft.next_page.callback(click)
        self.assertIn("B" * 60, click.response.edit_message.await_args.kwargs["content"])
        await draft.post.callback(interaction(self.guild, 2))
        self.assertEqual(self.target.reply.await_count, 2)

    async def test_ai_timeout_stays_private(self):
        self.ai.side_effect = TimeoutError()
        result = await self.run_command()
        self.assertIn("too long", result["content"])
        self.event.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
        self.target.reply.assert_not_awaited()

    async def test_deleted_parent_does_not_block_reply(self):
        self.target.type = discord.MessageType.reply
        self.target.reference = NS(channel_id=2, message_id=4)
        self.channel.fetch_message.side_effect = [
            self.target, discord.NotFound(NS(status=404, reason="Not Found"), "deleted"),
        ]
        await self.run_command()
        self.assertIn(self.target.clean_content, self.ai.await_args.args[0])
        self.target.reply.assert_awaited_once()

    async def test_uncached_destination_must_be_in_same_server(self):
        self.guild.get_channel_or_thread.return_value = None
        self.guild.fetch_channel.side_effect = discord.InvalidData("another guild")
        result = await self.run_command(self.target.jump_url)
        self.assertIn("couldn't find", result["content"])
        self.channel.fetch_message.assert_not_awaited()
        self.ai.assert_not_awaited()

    async def test_deleted_target_after_draft_does_not_post(self):
        draft = (await self.run_command(preview=True))["view"]
        self.channel.fetch_message.side_effect = discord.NotFound(
            NS(status=404, reason="Not Found"), "deleted"
        )
        click = interaction(self.guild, 2)
        await draft.post.callback(click)
        self.assertIn("couldn't find", click.edit_original_response.await_args.kwargs["content"])
        self.target.reply.assert_not_awaited()

    async def test_handles_partial_delivery_without_retrying(self):
        self.ai.return_value = "a" * 2000
        self.target.reply.side_effect = [
            NS(jump_url="https://discord.com/channels/1/2/90"),
            discord.Forbidden(NS(status=403, reason="Forbidden"), "no access"),
        ]
        result = await self.run_command()
        self.assertIn("1 of 2", result["content"])
        self.assertIn("/2/90", result["content"])
        self.assertEqual(self.target.reply.await_count, 2)

    async def test_expired_preview_does_not_post(self):
        draft = (await self.run_command(preview=True))["view"]
        await draft.on_timeout()
        self.assertIsNone(self.event.edit_original_response.await_args.kwargs["view"])
        self.target.reply.assert_not_awaited()
