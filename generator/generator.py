from typing import Optional

import torch
from PIL import Image
from diffusers import (
    AutoencoderKL,
    AuraFlowPipeline,
    ControlNetModel,
    DiffusionPipeline,
    FluxControlNetModel,
    FluxControlNetPipeline,
    FluxPipeline,
    LMSDiscreteScheduler,
    StableDiffusionControlNetPipeline,
    StableDiffusionPipeline,
    StableDiffusionXLControlNetPipeline,
)
from config import IMAGE_HEIGHT, IMAGE_WIDTH
from dto.input_params.gen_model_type import Type
from utils import get_full_path
from .generator_utils import apply_memory_optimizations, resolve_device, resolve_dtype
from .sdxl import SDXL

MODEL_IDS = {
    Type.FLUX: "black-forest-labs/FLUX.1-schnell",
    Type.AURA_FLOW: "fal/AuraFlow",
    Type.SD: "stable-diffusion-v1-5/stable-diffusion-v1-5",
    Type.SDXL: "stabilityai/stable-diffusion-xl-base-1.0",
}
SDXL_VAE_ID = "madebyollin/sdxl-vae-fp16-fix"
CONTROLNET_IDS = {
    Type.SD: "lllyasviel/sd-controlnet-canny",
    Type.SDXL: "diffusers/controlnet-canny-sdxl-1.0",
    Type.FLUX: "InstantX/FLUX.1-dev-Controlnet-Canny",
}

FLUX_STEPS = 4
FLUX_GUIDANCE_SCALE = 0.0
FLUX_MAX_SEQUENCE_LENGTH = 256
AURAFLOW_STEPS = 50
AURAFLOW_GUIDANCE_SCALE = 3.5


def main(
        prompt: str,
        model_type: Type,
        output_path: str,
        fallback_image: Optional[str] = None,
        control_image_path: Optional[str] = None
):
    if model_type == Type.FALLBACK:
        if fallback_image is not None:
            image = Image.open(fallback_image)
            image.save(get_full_path(output_path))
        return
    try:
        if control_image_path is None:
            generate_without_control_net(prompt, model_type)
        else:
            generate_with_control_net(prompt, model_type, control_image_path)
    except Exception as e:
        if fallback_image is not None:
            image = Image.open(fallback_image)
            image.save(get_full_path(output_path))


def _get_pipeline(factory):
    device = resolve_device()
    pipe = factory(device).to(device)
    apply_memory_optimizations(pipe, device)
    return pipe


def _flux_dtype(device: str) -> torch.dtype:
    return torch.bfloat16 if device in ("cuda", "mps") else torch.float32


def _load_sdxl_base() -> DiffusionPipeline:
    dtype = resolve_dtype(torch.float16)
    kwargs = dict(
        use_safetensors=True,
        torch_dtype=dtype,
        scheduler=LMSDiscreteScheduler(
            beta_start=0.00085,
            beta_end=0.012,
            beta_schedule="scaled_linear",
            num_train_timesteps=1000,
        ),
    )
    if dtype == torch.float16:
        kwargs["variant"] = "fp16"
        kwargs["vae"] = AutoencoderKL.from_pretrained(SDXL_VAE_ID).to(torch.float16)
    return DiffusionPipeline.from_pretrained(MODEL_IDS[Type.SDXL], **kwargs)


def _load_sdxl_controlnet() -> StableDiffusionXLControlNetPipeline:
    dtype = resolve_dtype(torch.float16)
    controlnet = ControlNetModel.from_pretrained(CONTROLNET_IDS[Type.SDXL], torch_dtype=dtype)
    kwargs = dict(
        controlnet=controlnet,
        use_safetensors=True,
        torch_dtype=dtype,
        scheduler=LMSDiscreteScheduler(
            beta_start=0.00085,
            beta_end=0.012,
            beta_schedule="scaled_linear",
            num_train_timesteps=1000,
        ),
    )
    if dtype == torch.float16:
        kwargs["variant"] = "fp16"
        kwargs["vae"] = AutoencoderKL.from_pretrained(SDXL_VAE_ID).to(torch.float16)
    return StableDiffusionXLControlNetPipeline.from_pretrained(MODEL_IDS[Type.SDXL], **kwargs)


def generate_without_control_net(
        prompt: str,
        model_type: Type,
        output_path: str
):
    device = resolve_device()

    if model_type == Type.FLUX:
        pipeline = _get_pipeline(
            factory=lambda dev: FluxPipeline.from_pretrained(
                MODEL_IDS[Type.FLUX],
                torch_dtype=_flux_dtype(dev),
            ),
        )
        image = pipeline(
            prompt,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
            guidance_scale=FLUX_GUIDANCE_SCALE,
            num_inference_steps=FLUX_STEPS,
            max_sequence_length=FLUX_MAX_SEQUENCE_LENGTH,
        ).images[0]
    elif model_type == Type.AURA_FLOW:
        pipeline = _get_pipeline(
            factory=lambda dev: AuraFlowPipeline.from_pretrained(
                MODEL_IDS[Type.AURA_FLOW],
                torch_dtype=resolve_dtype(torch.float16),
            ),
        )
        image = pipeline(
            prompt=prompt,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
            num_inference_steps=AURAFLOW_STEPS,
            guidance_scale=AURAFLOW_GUIDANCE_SCALE,
        ).images[0]
    elif model_type == Type.SD:
        pipeline = _get_pipeline(
            factory=lambda dev: StableDiffusionPipeline.from_pretrained(
                MODEL_IDS[Type.SD],
                torch_dtype=resolve_dtype(torch.float16),
            ),
        )
        image = pipeline(
            prompt,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
        ).images[0]
    elif model_type == Type.SDXL:
        pipeline = _get_pipeline(factory=_load_sdxl_base)
        sdxl = SDXL(
            pipeline,
            width=IMAGE_WIDTH,
            height=IMAGE_HEIGHT,
            torch_device=device,
        )
        image = sdxl.inference(prompt)[0]
    else:
        raise ValueError(f'Unknown type of model - {model_type}.')

    image.save(get_full_path(output_path))


def generate_with_control_net(
        prompt: str,
        model_type: Type,
        output_path: str,
        control_image_path: str
):
    control_image = Image.open(control_image_path).resize((IMAGE_WIDTH, IMAGE_HEIGHT))

    if model_type == Type.FLUX:
        pipeline = _get_pipeline(
            factory=lambda dev: FluxControlNetPipeline.from_pretrained(
                MODEL_IDS[Type.FLUX],
                controlnet=FluxControlNetModel.from_pretrained(
                    CONTROLNET_IDS[Type.FLUX],
                    torch_dtype=_flux_dtype(dev),
                ),
                torch_dtype=_flux_dtype(dev),
            ),
        )
        image = pipeline(
            prompt,
            control_image=control_image,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
            guidance_scale=FLUX_GUIDANCE_SCALE,
            num_inference_steps=FLUX_STEPS,
            max_sequence_length=FLUX_MAX_SEQUENCE_LENGTH,
        ).images[0]
    elif model_type == Type.SD:
        pipeline = _get_pipeline(
            factory=lambda dev: StableDiffusionControlNetPipeline.from_pretrained(
                MODEL_IDS[Type.SD],
                controlnet=ControlNetModel.from_pretrained(
                    CONTROLNET_IDS[Type.SD],
                    torch_dtype=resolve_dtype(torch.float16),
                ),
                torch_dtype=resolve_dtype(torch.float16),
            ),
        )
        image = pipeline(
            prompt,
            image=control_image,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
        ).images[0]
    elif model_type == Type.SDXL:
        pipeline = _get_pipeline(factory=_load_sdxl_controlnet)
        image = pipeline(
            prompt=prompt,
            image=control_image,
            height=IMAGE_HEIGHT,
            width=IMAGE_WIDTH,
        ).images[0]
    elif model_type == Type.AURA_FLOW:
        raise ValueError(
            'AuraFlow has no compatible public Canny ControlNet checkpoint; '
            'use FLUX, SD or SDXL with a control_image.'
        )
    else:
        raise ValueError(f'Unknown type of model - {model_type}.')

    image.save(get_full_path(output_path))


if __name__ == "__main__":
    main("plan", Type.FLUX)
