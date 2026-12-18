"""Validate a pinned, locally provisioned model bundle without loading it."""
from dataclasses import dataclass
from .model_integrity import verify_model

@dataclass(frozen=True)
class ModelFile:
    path: str
    sha256: str
    size_bytes: int

@dataclass(frozen=True)
class ModelBundle:
    revision: str
    files: tuple[ModelFile, ...]

    def verify(self, root):
        if not self.revision.strip() or not self.files:
            raise ValueError("Pinned revision and files required")
        names = [f.path.replace(chr(92), "/").casefold() for f in self.files]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate model paths")
        failures = []
        for f in self.files:
            try:
                valid = verify_model(root, f.path, f.sha256, f.size_bytes)
            except FileNotFoundError:
                valid = False
            if not valid:
                failures.append(f.path)
        return tuple(failures)