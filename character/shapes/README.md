# Body shapes of the Pehlwan (patla, mota, murgi)

Made from our own pose pictures (no other character or art), by warping them like "liquify":

| Pose | From | How |
|---|---|---|
| `patla` | `canva-export/stand_2.png` | thin arms, narrow chest, thin legs (`warp.py patla`) |
| `mota` | `canva-export/surprised_2.png` | round belly and cheeks, thick legs (`warp.py mota`), then the stretched-shirt belly (`belly.py ... 1010 1045 350 200`) |
| `murgi` | `canva-export/stand_2.png` | bigger arms and chest on thin "chicken" legs (`warp.py murgi`) |

Before `engine/add_pose.py`, the lowest 16% of each picture is clamped to grey 238 so the white
shoes are not cut out as background. Then `python3 engine/add_pose.py <name> <picture>`.
