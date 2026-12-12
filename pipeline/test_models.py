import time
import torch
from PIL import Image
from transformers import (
    GroundingDinoProcessor,
    GroundingDinoForObjectDetection,
    Sam2Processor,
    Sam2Model,
    CLIPProcessor,
    CLIPModel,
)

device = "mps" if torch.backends.mps.is_available() else "cpu"
print("Using device:", device)

GD_PATH = "/Users/gaia/.cache/huggingface/hub/models--IDEA-Research--grounding-dino-base/snapshots/12bdfa3120f3e7ec7b434d90674b3396eccf88eb"
SAM2_PATH = "/Users/gaia/.cache/huggingface/hub/models--facebook--sam2.1-hiera-large/snapshots/665f8e2ad61cf5f53d65644ff27c8ee525124610"
CLIP_PATH = "/Users/gaia/.cache/huggingface/hub/models--openai--clip-vit-base-patch16/snapshots/57c216476eefef5ab752ec549e440a49ae4ae5f3"

t0 = time.time()
gd_proc = GroundingDinoProcessor.from_pretrained(GD_PATH)
gd_model = GroundingDinoForObjectDetection.from_pretrained(GD_PATH).to(device).eval()
sam_proc = Sam2Processor.from_pretrained(SAM2_PATH)
sam_model = Sam2Model.from_pretrained(SAM2_PATH).to(device).eval()
clip_proc = CLIPProcessor.from_pretrained(CLIP_PATH)
clip_model = CLIPModel.from_pretrained(CLIP_PATH).to(device).eval()
print(f"Loaded all 3 models in {time.time()-t0:.2f}s")

thumb_path = "/Users/gaia/what held up/scratch/thumbnails/6a6u6p6IvEo.jpg"
img = Image.open(thumb_path).convert("RGB")
text = "protest sign. placard. poster. banner. cardboard sign."
t1 = time.time()
inputs = gd_proc(images=img, text=text, return_tensors="pt").to(device)
with torch.no_grad():
    outputs = gd_model(**inputs)
results = gd_proc.post_process_grounded_object_detection(
    outputs,
    inputs.input_ids,
    threshold=0.22,
    text_threshold=0.18,
    target_sizes=[img.size[::-1]],
)[0]
print(f"GroundingDINO inference ({time.time()-t1:.2f}s) -> {len(results['boxes'])} detections:")
for box, score, label in zip(results["boxes"], results["scores"], results["text_labels"]):
    print(f"  {label}: {score:.3f} -> {[round(x,1) for x in box.tolist()]}")

if len(results["boxes"]) > 0:
    boxes_list = [results["boxes"].cpu().tolist()]
    t2 = time.time()
    sam_in = sam_proc(images=img, input_boxes=boxes_list, return_tensors="pt").to(device)
    with torch.no_grad():
        sam_out = sam_model(**sam_in)
    masks = sam_proc.post_process_masks(sam_out.pred_masks.cpu(), sam_in["original_sizes"])[0]
    print(f"SAM 2.1 batched mask shape ({time.time()-t2:.2f}s):", masks.shape)
