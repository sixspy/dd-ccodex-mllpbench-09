"""MLLP 与 HL7 物理层常量。"""

from __future__ import annotations

# MLLP framing bytes
SB = 0x0B  # start block (VT)
EB = 0x1C  # end block (FS)
CR = 0x0D  # carriage return after EB

# HL7 v2 delimiters (defaults after MSH)
FIELD_SEP = "|"
ENCODING_CHARS = "^~\\&"
COMPONENT_SEP = "^"
REPETITION_SEP = "~"
ESCAPE_CHAR = "\\"
SUBCOMPONENT_SEP = "&"

MAX_FRAME_BYTES = 2_000_000
MAX_SEGMENTS_PER_MESSAGE = 256