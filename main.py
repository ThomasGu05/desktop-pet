import sys
import tkinter as tk

window = tk.Tk()
window.overrideredirect(True)
window.attributes("-topmost", True)

if sys.platform == "win32":
    transparent_color = "#ff00ff"
    window.attributes("-transparentcolor", transparent_color)

elif sys.platform == "darwin":
    transparent_color = "systemTransparent"
    window.attributes("-transparent", True)

else:
    transparent_color = "white"

window.title("我的桌宠")
window.geometry("250x250")
window.configure(bg=transparent_color)

label = tk.Label(
    window,
    text="这里以后放桌宠！",
    font=("", 18),
    bg=transparent_color,
    borderwidth=0,
    highlightthickness=0
)
label.pack(expand=True)

window.bind("<Escape>", lambda event: window.destroy())

window.mainloop()