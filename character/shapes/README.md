# Body shapes of the Pehlwan (patla, mota, murgi, latki, plank-neeche, plank-upar)

Made from our own pose pictures (no other character or art), by warping them like "liquify":

| Pose | From | How |
|---|---|---|
| `patla` | `canva-export/stand_2.png` | thin arms, narrow chest, thin legs (`warp.py patla`) |
| `mota` | `canva-export/surprised_2.png` | round belly and cheeks, thick legs (`warp.py mota`), then the stretched-shirt belly (`belly.py ... 1010 1045 350 200`) |
| `murgi` | `canva-export/stand_2.png` | bigger arms and chest on thin "chicken" legs (`warp.py murgi`) |
| `latki` | `canva-export/pushup_2.png` | push-up with sagging hips, the wrong form (`sag.py out.png 190`; the floor shadow between feet and hands is removed first) |
| `plank-neeche` | `canva-export/plank_2.png` | forearm plank with the hips sagging down, the wrong form (`hips.py out.png 250`) |
| `plank-upar` | `canva-export/plank_2.png` | forearm plank with the hips piked up, the wrong form (`hips.py out.png -230`) |

Before `engine/add_pose.py`, the lowest 16% of each picture is clamped to grey 238 so the white
shoes are not cut out as background. Then `python3 engine/add_pose.py <name> <picture>`.
