"""Text navigation and SSML slicing with original display coordinates."""

import re
import xml.etree.ElementTree as ET
from bisect import bisect_right

from address_utils import SpeechMap


def sentence_starts(text):
    starts = [match.start() for match in re.finditer(
        r"\S[\s\S]*?(?:[.!?…]+[\"'’”»)]*(?=\s|$)|\n|$)", text
    ) if match.group().strip()]
    return starts or [0]


def sentence_target(text, position, direction):
    starts = sentence_starts(text)
    index = bisect_right(starts, position) - 1
    return starts[max(0, min(len(starts) - 1, index + direction))]


def paragraph_target(text, position, direction):
    # Blank lines separate paragraphs. Text copied from some applications uses
    # a single newline per paragraph instead, so support that form as well.
    separator = r"\n[ \t\r]*\n+" if re.search(r"\n[ \t\r]*\n", text) else r"\r?\n"
    starts = []
    start = 0
    for boundary in [*re.finditer(separator, text), None]:
        end = boundary.start() if boundary is not None else len(text)
        match = re.search(r"\S", text[start:end])
        if match:
            starts.append(start + match.start())
        if boundary is not None:
            start = boundary.end()
    if not starts:
        return 0
    index = bisect_right(starts, position) - 1
    return starts[max(0, min(len(starts) - 1, index + direction))]


def word_target(text, position):
    """Snap a click to its word, or the next word when clicking whitespace."""
    for match in re.finditer(r"\S+", text):
        if position < match.end():
            return match.start()
    return None


def slice_speech(ssml, speech_map, display_offset):
    """Preserve SSML styling and address replacements when restarting speech."""
    spoken_offset = next((i for i, (_, end) in enumerate(speech_map.positions)
                          if end > display_offset), len(speech_map.text))
    # A shortened address maps every spoken character to the same display span.
    # Always restart that replacement from its beginning.
    while (spoken_offset > 0 and spoken_offset < len(speech_map.positions)
           and speech_map.positions[spoken_offset - 1] == speech_map.positions[spoken_offset]):
        spoken_offset -= 1
    mapped = SpeechMap()
    mapped.text = speech_map.text[spoken_offset:]
    mapped.positions = speech_map.positions[spoken_offset:]
    remaining = spoken_offset

    def trim_text(value):
        nonlocal remaining
        value = value or ""
        count = min(remaining, len(value))
        remaining -= count
        return value[count:]

    def trim_node(node):
        node.text = trim_text(node.text)
        for child in list(node):
            before = remaining
            trim_node(child)
            child.tail = trim_text(child.tail)
            # Drop pauses belonging to the skipped prefix.
            if before > 0 and child.tag.rsplit("}", 1)[-1] == "break":
                tail = child.tail
                index = list(node).index(child)
                node.remove(child)
                if index:
                    previous = node[index - 1]
                    previous.tail = (previous.tail or "") + tail
                else:
                    node.text = (node.text or "") + tail

    document = ET.fromstring(ssml)
    trim_node(document)
    ET.register_namespace("", "http://www.w3.org/2001/10/synthesis")
    return ET.tostring(document, encoding="unicode"), mapped
