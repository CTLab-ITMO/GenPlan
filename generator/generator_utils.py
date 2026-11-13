import torch


def resolve_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"


def resolve_dtype(preferred: torch.dtype = torch.float16) -> torch.dtype:
    if resolve_device() == "cpu":
        return torch.float32
    return preferred


def apply_memory_optimizations(pipe, device: str) -> None:
    if device == "cuda":
        return
    if hasattr(pipe, "enable_vae_tiling"):
        pipe.enable_vae_tiling()
    if device == "mps" and hasattr(pipe, "enable_attention_slicing"):
        pipe.enable_attention_slicing()
