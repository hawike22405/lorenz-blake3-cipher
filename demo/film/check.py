from PIL import Image
from shots import paint
from stage import B, data, still

for k in ["github", "full"]:
    scenes = data("film/" + k + ".json")
    board = Image.new("RGB", (4 * 422, 240 * ((len(scenes) + 3) // 4)))
    for j, v in enumerate(scenes):
        d = v["end"] - v["start"]
        for u in (0.02, 0.36, 0.78, 0.97):
            paint(v["name"], u * d, d, k == "github")
            if u == 0.78:
                board.paste(still().resize((420, 236)), (j % 4 * 422, j // 4 * 240))
    board.save(B / (k + "-sheet.jpg"), quality=94)
