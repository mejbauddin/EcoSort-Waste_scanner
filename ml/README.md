# Machine learning

One pretrained classifier, one review rule, one accuracy script. The network is
not trained here; our work is the photo pipeline, the threshold, the evaluation
and the integration.

## Files

```
model.py           photo checks, preprocessing, inference, needs_review()
evaluate.py        accuracy over folders of labelled photos
test_model.py      four tests, no database needed
requirements.txt   onnxruntime, numpy, Pillow
models/iany-waste-v1.onnx    MobileNetV2, 8.9 MB, CPU
models/NOTICE.txt  source link, revision and class order
```

## The model

`iany-waste-v1` is a MobileNetV2 trained by iAny on waste photos and published on
Hugging Face under CC BY 4.0. The file runs unchanged through ONNX Runtime on the
CPU inside the backend container, so there is no outside call and no GPU.

Seven outputs, in this order: `can, glass, organic, other, paper, plastic_bottle,
plastic_other`. The order matters, because index *i* of the model output is the
score for `LABELS[i]`.

## Preprocessing

1. Bytes in, size checked against `MAX_BYTES` (8 MB).
2. Pillow opens it; only JPEG, PNG and WebP are accepted.
3. At least 32 pixels per side, at most 24 megapixels.
4. `exif_transpose`, so a photo taken sideways arrives upright.
5. Transparent pixels are pasted on white, then the image becomes RGB.
6. `ImageOps.fit` centre-crops to 224x224, and colours are scaled to -1..1.

That last step is the only "feature engineering": the geometry and the range the
network expects, nothing hand-crafted.

## Output and the review rule

The seven numbers are probabilities. We sort them, keep three, and flag the scan
when the best score is below **0.70** or the answer is `other`. The flag is stored
with the row, so History still shows the original judgement after a correction.

## Running it

```bash
cd ml
pip install -r requirements.txt
python -m unittest -v test_model.py          # four tests, about a second
```

Measure accuracy on your own photos, one folder per label:

```
photos/can/  photos/glass/  photos/paper/
```

```bash
bash scripts/evaluate.sh
```

## Our numbers

75% on the four demo photos, 38% on a set of 42 campus photos we took ourselves.
The same weights get 85% on TrashNet and 47% on RealWaste. So it is fine on clean
studio photos and weak on messy real ones — which is why the app asks a person
when the score is low.

## Things to be able to explain

- Why a pretrained file is acceptable: the guideline allows public datasets and
  pretrained models, and forbids only wrapping an external AI API. Ours runs
  locally, and the preparation, threshold and evaluation are ours.
- Why the glass jar is called a plastic bottle at 83%: glass, clear plastic and
  metal share reflections; it is the demo case for "a high score can still be
  wrong".
- Why the threshold is 0.70: below that the seven classes overlap too much to
  trust, and `other` is the "I don't know" class, so it always goes to a person.
