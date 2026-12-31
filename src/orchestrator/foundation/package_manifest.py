"""What the executable was built with (FR-SEC-08, D1).

The build compiles a generated copy of this module from its staging folder, so these values
are part of the program and never read from the unpack folder. A source checkout keeps them
empty; a compiled program that has them empty runs no package script.
"""

#: Unpack folder below the user's cache folder.
UNPACK_PARTS: tuple[str, ...] = ()

#: Path below the package root ("/" separated) to SHA-256, for every shipped data file.
FILE_HASHES: dict[str, str] | None = None
