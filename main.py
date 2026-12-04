import sys
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk, ImageSequence

window = tk.Tk()
window.overrideredirect(True)
window.attributes("-topmost", True)

if sys.platform == "win32":
    transparent_color = "#ff00ff"
    window.attributes("-transparentcolor", transparent_color)

elif sys.platform == "darwin":
    transparent_color = "white"
    window.attributes("-transparent", True)

else:
    transparent_color = "white"

window.title("我的桌宠")
window.geometry("250x250+300+300")
window.configure(bg=transparent_color)

canvas = tk.Canvas(
    window,
    width=250,
    height=250,
    bg=transparent_color,
    borderwidth=0,
    highlightthickness=0
)
canvas.pack()

pet_image = canvas.create_image(125, 125, anchor="center")

gif_path = Path(__file__).resolve().parent / "assets" / "Anon.gif"

frames = []
durations = []

with Image.open(gif_path) as gif:
    for frame in ImageSequence.Iterator(gif):
        duration = frame.info.get("duration", 100)
        image = frame.convert("RGBA")
        image.thumbnail((250,250))
        frames.append(ImageTk.PhotoImage(image))
        durations.append(max(20,duration))


window.bind("<Escape>", lambda event: window.destroy())

def play_frame(index):
    canvas.itemconfigure(pet_image, image=frames[index])
    next_index = (index + 1) % len(frames)
    window.after(durations[index], play_frame, next_index)

play_frame(0)

window.mainloop()