import queue
import os
import tkinter as tk
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock, patch

from markdown_utils import process_markdown
from playback_navigation import paragraph_target, sentence_target, slice_speech, word_target


class NavigationTests(unittest.TestCase):
    def test_paragraphs_with_wrapped_lines_and_blank_lines(self):
        text = "  Första stycket\nfortsätter här.\n\n  Andra stycket.\n\nSista."
        second, last = text.index("Andra"), text.index("Sista")
        self.assertEqual(paragraph_target(text, 10, 1), second)
        self.assertEqual(paragraph_target(text, second + 5, -1), 2)
        self.assertEqual(paragraph_target(text, second, 1), last)
        self.assertEqual(paragraph_target(text, last, 1), last)
        self.assertEqual(paragraph_target(text, 2, -1), 2)

    def test_single_line_paragraphs_and_windows_newlines(self):
        text = "Ett\r\nTvå\r\nTre"
        self.assertEqual(paragraph_target(text, 0, 1), text.index("Två"))
        self.assertEqual(paragraph_target("En enda paragraf.", 5, 1), 0)
        self.assertEqual(paragraph_target(" \n ", 0, 1), 0)

    def test_short_hops_and_clicks(self):
        text = "Första meningen. Andra!\nSista?"
        self.assertEqual(sentence_target(text, 7, 1), text.index("Andra"))
        self.assertEqual(sentence_target(text, text.index("Sista"), -1), text.index("Andra"))
        self.assertEqual(word_target(text, 3), 0)
        self.assertEqual(word_target(text, text.index(" Andra")), text.index("Andra"))
        self.assertIsNone(word_target(text, len(text)))

    def test_slice_preserves_emphasis_and_absolute_mapping(self):
        display, ssml, _, mapping = process_markdown(
            "# Rubrik\n\nFörsta **andra tredje** och *fjärde*.",
            "sv-SE-MattiasNeural", include_mapping=True)
        offset = display.index("tredje")
        sliced, mapped = slice_speech(ssml, mapping, offset)
        doc = ET.fromstring(sliced)
        self.assertEqual("".join(doc.itertext()), "tredje och fjärde.")
        self.assertEqual(mapped.find_word("tredje"), (offset, 6))
        self.assertEqual(mapped.find_word("fjärde"), (display.index("fjärde"), 6))
        self.assertTrue(any(node.text == "tredje" for node in doc.iter()
                            if node.tag.endswith("emphasis")))
        self.assertFalse(any(node.tag.endswith("break") for node in doc.iter()))
        self.assertEqual(mapping.search_pos, 0)

    def test_jump_into_address_uses_whole_replacement(self):
        for mode in ("short", "skip", "read"):
            display, ssml, _, mapping = process_markdown(
                "Före https://example.com efter.", "sv-SE-MattiasNeural",
                mode, include_mapping=True)
            offset = display.index("example")
            sliced, mapped = slice_speech(ssml, mapping, offset)
            spoken = "".join(ET.fromstring(sliced).itertext())
            if mode == "short":
                self.assertTrue(spoken.startswith("länk finns"))
                start, length = mapped.find_word("länk")
                self.assertEqual(display[start:start + length], "https://example.com")
            self.assertEqual(mapped.find_word("efter"), (display.index("efter"), 5))

    def test_late_events_cannot_close_restarted_window(self):
        import main
        display, ssml, tags, mapping = process_markdown(
            "Första.\n\nAndra.", "sv-SE-MattiasNeural", include_mapping=True)
        events = queue.Queue()
        old_engine = Mock(message_token="old")
        new_engine = Mock(message_token="new")
        window = Mock()
        state = dict(tts_engine=old_engine, playback_window=window,
                     playback_text=display, playback_ssml=ssml,
                     playback_tags=tags, playback_speech_map=mapping,
                     playback_position=0, playback_token="old",
                     pending_word_events=[{"audio_offset_ms": 100}],
                     word_queue=events, root=Mock())
        with patch.multiple(main, **state), patch.object(main, "TTSEngine", return_value=new_engine), \
                patch.object(main.threading, "Thread") as thread:
            main.on_skip(1)
            old_engine.stop.assert_called_once()
            self.assertEqual(main.playback_position, display.index("Andra"))
            self.assertEqual(main.pending_word_events, [])
            thread.return_value.start.assert_called_once()
            events.put({"type": "done", "token": "old"})
            events.put({"type": "word", "token": "old", "offset": 0, "length": 6})
            main.poll_word_queue()
            self.assertIs(main.tts_engine, new_engine)
            window.close.assert_not_called()

    def test_stopped_engine_does_not_restart_when_worker_begins_late(self):
        from tts_engine import TTSEngine
        engine = TTSEngine(queue.Queue())
        engine.stop()
        with patch("tts_engine.config_loader.load") as load:
            engine.speak("text", "<speak>text</speak>")
            load.assert_not_called()


@unittest.skipUnless(os.environ.get("TTS_GUI_TESTS") == "1", "Requires a desktop session")
class PlaybackNavigationGuiTests(unittest.TestCase):
    def test_buttons_shortcuts_click_and_full_text(self):
        from playback_window import PlaybackWindow
        root = tk.Tk()
        root.withdraw()
        skip, seek = Mock(), Mock()
        text = "Första stycket.\n\nAndra stycket."
        window = PlaybackWindow(root, text, Mock(), on_seek=seek, on_skip=skip)
        try:
            root.update()
            buttons = [child for frame in window.win.winfo_children()
                       for child in frame.winfo_children() if child.winfo_class() == "TButton"]
            for label, direction in (("← Föregående stycke", -1), ("Nästa stycke →", 1)):
                next(button for button in buttons if button.cget("text") == label).invoke()
                skip.assert_called_with(direction)
            window.win.focus_force()
            root.update()
            window.win.event_generate("<Alt-Right>")
            root.update()
            skip.assert_called_with(1, "sentence")
            window.win.event_generate("<Alt-Left>")
            root.update()
            skip.assert_called_with(-1, "sentence")
            tw = window._text_widget
            x, y, _, _ = tw.bbox("3.0")
            tw.event_generate("<Button-1>", x=x + 1, y=y + 2)
            root.update()
            seek.assert_called_with(text.index("Andra"))
            window.highlight_word(text.index("Andra"), 5)
            self.assertEqual(tw.get("1.0", "end-1c"), text)
            self.assertEqual(tw.get(*tw.tag_ranges("highlight")), "Andra")
        finally:
            window.close()
            root.destroy()


if __name__ == "__main__":
    unittest.main()
