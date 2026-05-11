"""Minimal widget test — run this to diagnose rendering issues."""
import tkinter as tk
from tkinter import ttk

root = tk.Tk()
root.title("Widget Test")
root.geometry("500x400")

# Try every widget type
row = 0

tk.Label(root, text="tk.Label (no bg)").grid(row=row, column=0, sticky="w", padx=5, pady=2)
tk.Entry(root, width=20).grid(row=row, column=1, padx=5, pady=2)
row += 1

ttk.Label(root, text="ttk.Label (no bg)").grid(row=row, column=0, sticky="w", padx=5, pady=2)
row += 1

tk.Label(root, text="tk.Label bg=red", bg="red", fg="white").grid(row=row, column=0, sticky="w", padx=5, pady=2)
row += 1

tk.Label(root, text="tk.Label bg=#e8e8e8", bg="#e8e8e8").grid(row=row, column=0, sticky="w", padx=5, pady=2)
row += 1

tk.Scale(root, from_=0, to=100, orient="horizontal").grid(row=row, column=0, sticky="ew", padx=5, pady=2)
row += 1

ttk.Scale(root, from_=0, to=100, orient="horizontal").grid(row=row, column=0, sticky="ew", padx=5, pady=2)
row += 1

tk.Spinbox(root, from_=0, to=9, width=5).grid(row=row, column=0, sticky="w", padx=5, pady=2)
row += 1

ttk.Spinbox(root, from_=0, to=9, width=5).grid(row=row, column=0, sticky="w", padx=5, pady=2)
row += 1

tk.Canvas(root, width=50, height=50, bg="yellow").grid(row=row, column=0, padx=5, pady=2)
row += 1

ttk.Progressbar(root, length=200, mode="determinate", value=50).grid(row=row, column=0, padx=5, pady=2)
row += 1

tk.Button(root, text="tk.Button works").grid(row=row, column=0, padx=5, pady=2)
row += 1

ttk.Button(root, text="ttk.Button").grid(row=row, column=0, padx=5, pady=2)
row += 1

print("Window displayed. Which widgets are visible?")
root.mainloop()
