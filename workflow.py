"""Native Ideogram 4.6 graphs derived from akhaliq's pinned TurboTime workflow."""
def graph(prompt, width, height, steps, seed, reference=None, magic=True, snapback=True):
    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}
    g = {
        "1": node("UNETLoader", unet_name="ideogram_4.6_int8_convrot.safetensors", weight_dtype="default"),
        "2": node("CLIPLoader", clip_name="qwen3vl_8b_int8_convrot.safetensors", type="ideogram4", device="default"),
        "3": node("VAELoader", vae_name="flux2-vae.safetensors"),
        "4": node("LoraLoaderModelOnly", model=["1", 0], lora_name="ideogram_4_turbotime_v1.safetensors", strength_model=1.0),
        "9": node("CLIPTextEncode", clip=["2", 0], text=prompt),
        "10": node("KSamplerSelect", sampler_name="euler"),
        "11": node("RandomNoise", noise_seed=seed),
        "12": node("BasicGuider", model=["4", 0], conditioning=["9", 0]),
        "13": node("SamplerCustomAdvanced", noise=["11", 0], guider=["12", 0], sampler=["10", 0], sigmas=["15", 0], latent_image=["17", 0]),
        "14": node("VAEDecode", samples=["13", 0], vae=["3", 0]),
        "15": node("Ideogram4Scheduler", steps=steps, width=width, height=height, mu=1.25, std=2.25, alpha=0.25),
        "17": node("EmptyFlux2LatentImage", width=width, height=height, batch_size=1),
        "18": node("SaveImage", images=["14", 0], filename_prefix="Ideogram-TurboTime"),
    }
    if magic:
        g["5"] = node("LoraLoader", model=["1", 0], clip=["2", 0],
                      lora_name="qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors", strength_model=0.0, strength_clip=1.0)
        g["7"] = node("Ideogram46MagicPrompt", clip=["5", 1], prompt=prompt, width=width, height=height,
                      seed=seed, max_length=2048, temperature=0.7, top_k=20, top_p=0.8)
        g["9"]["inputs"]["text"] = ["7", 0]
    if reference:
        g["20"] = node("LoadImage", image=reference)
        g["21"] = node("ImageScale", image=["20", 0], upscale_method="lanczos", width=width, height=height, crop="disabled")
        g["22"] = node("ReferenceMultiLatent", positive=["9", 0], vae=["3", 0],
                       resolution="keep resolution", **{"images.image0": ["21", 0]})
        g["12"]["inputs"]["conditioning"] = ["22", 0]
        g["13"]["inputs"]["latent_image"] = ["22", 2]
        if magic:
            g["7"]["inputs"]["images.image1"] = ["21", 0]
        if snapback:
            g["23"] = node("Ideogram46Snapback", image=["14", 0], reference=["21", 0],
                           change_threshold=15.0, blur=8.0, feather=60.0, shade_match=True)
            g["18"]["inputs"]["images"] = ["23", 0]
    return g

