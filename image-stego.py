import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import numpy as np
import cv2

def text_to_binary(text):
    return ''.join(format(ord(char), '08b') for char in text) + '1111111111111110'

def binary_to_text(binary):
    chars = [binary[i:i+8] for i in range(0, len(binary), 8)]
    return ''.join(chr(int(char, 2)) for char in chars if char != '11111111')

def lsb_steganography(image, secret_data):
    binary_data = text_to_binary(secret_data)
    data_index = 0
    img = image.copy()
    h, w, _ = img.shape
    for row in range(h):
        for col in range(w):
            for channel in range(3):
                if data_index < len(binary_data):
                    img[row, col, channel] = (img[row, col, channel] & 254) | int(binary_data[data_index])
                    data_index += 1
    return img

def lsb_extraction(image):
    binary_data = ""
    for row in image:
        for col in row:
            for channel in col:
                binary_data += str(channel & 1)
                if binary_data.endswith('1111111111111110'):
                    return binary_to_text(binary_data[:-16])
    return ""



def permutation_steganography(image, secret_data):
    secret_bytes = bytearray(secret_data, 'utf-8')
    secret_bytes.append(0)
    img = image.copy()
    np.random.seed(42)
    indices = np.random.permutation(img.size)
    flat_img = img.flatten()
    for i, byte in enumerate(secret_bytes):
        flat_img[indices[i]] = byte
    return flat_img.reshape(image.shape)

def permutation_extraction(image):
    np.random.seed(42)
    indices = np.random.permutation(image.size)
    flat_img = image.flatten()
    extracted_bytes = bytearray()
    for i in indices:
        if flat_img[i] == 0:
            break
        extracted_bytes.append(flat_img[i])
    return extracted_bytes.decode('utf-8', errors='ignore')


def bpcs_steganography(image, secret_data):
    secret_binary = ''.join(format(ord(char), '08b') for char in secret_data) + '1111111111111110'
    img = image.copy()
    h, w, _ = img.shape
    idx = 0
    for row in range(h):
        for col in range(w):
            for channel in range(3):
                if idx < len(secret_binary):
                    img[row, col, channel] = (img[row, col, channel] & 0b11111110) | int(secret_binary[idx])
                    idx += 1
    return img

def bpcs_extraction(image):
    binary_data = ""
    for row in image:
        for col in row:
            for channel in col:
                binary_data += str(channel & 1)
                if binary_data.endswith('1111111111111110'):
                    return binary_to_text(binary_data[:-16])
    return "[ERROR: No hidden message found]"

def cssis_steganography(image, secret_data):
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    secret_binary = ''.join(format(ord(char), '08b') for char in secret_data) + '1111111111111110'
    idx = 0
    h, w = y.shape
    for i in range(h):
        for j in range(w):
            if idx < len(secret_binary):
                y[i, j] = (y[i, j] & 0b11111110) | int(secret_binary[idx])
                idx += 1
    modified_ycrcb = cv2.merge((y, cr, cb))
    return cv2.cvtColor(modified_ycrcb, cv2.COLOR_YCrCb2BGR)

def cssis_extraction(image):
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    y, _, _ = cv2.split(ycrcb)
    binary_data = ""
    for row in y:
        for pixel in row:
            binary_data += str(pixel & 1)
            if binary_data.endswith('1111111111111110'):
                return ''.join(chr(int(binary_data[i:i+8], 2)) for i in range(0, len(binary_data)-16, 8))
    return ""


def process_steganography():
    selected_method = method_var.get()
    action = action_var.get()
    file_path = filedialog.askopenfilename()
    if not file_path:
        return
    
    image = cv2.imread(file_path)
    
    if action == "Embed":
        secret_data = text_entry.get("1.0", tk.END).strip()
        if not secret_data:
            messagebox.showerror("Error", "Please enter secret data!")
            return
        if selected_method == "LSB":
            stego_image = lsb_steganography(image, secret_data)
        elif selected_method == "BPCS":
            stego_image = bpcs_steganography(image, secret_data)
        elif selected_method == "Permutation":
            stego_image = permutation_steganography(image, secret_data)
        elif selected_method == "CSSIS":
            stego_image = cssis_steganography(image, secret_data)
        else:
            messagebox.showerror("Error", "Invalid method selected!")
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG files", "*.png")])
        if save_path:
            cv2.imwrite(save_path, stego_image)
            messagebox.showinfo("Success", "Stego image saved successfully!")
    elif action == "Extract":
        if selected_method == "LSB":
            extracted_message = lsb_extraction(image)
        elif selected_method == "BPCS":
            extracted_message = bpcs_extraction(image)
        elif selected_method == "Permutation":
            extracted_message = permutation_extraction(image)
        elif selected_method == "CSSIS":
            extracted_message = cssis_extraction(image)
        else:
            messagebox.showerror("Error", "Invalid method selected!")
            return
        messagebox.showinfo("Extracted Message", extracted_message)

def update_textbox_state():
    if action_var.get() == "Extract":
        text_entry.config(state=tk.DISABLED)
    else:
        text_entry.config(state=tk.NORMAL)

root = tk.Tk()
root.title("Image Steganography Application")

method_var = tk.StringVar()
action_var = tk.StringVar()

tk.Label(root, text="Select Steganography Method:").pack()
tk.Radiobutton(root, text="LSB", variable=method_var, value="LSB").pack()
tk.Radiobutton(root, text="BPCS", variable=method_var, value="BPCS").pack()
tk.Radiobutton(root, text="Permutation", variable=method_var, value="Permutation").pack()
tk.Radiobutton(root, text="CSSIS", variable=method_var, value="CSSIS").pack()

tk.Label(root, text="Select Action:").pack()
tk.Radiobutton(root, text="Embed", variable=action_var, value="Embed", command=update_textbox_state).pack()
tk.Radiobutton(root, text="Extract", variable=action_var, value="Extract", command=update_textbox_state).pack()

tk.Label(root, text="Enter Secret Data:").pack()
text_entry = tk.Text(root, height=5, width=40)
text_entry.pack()

tk.Button(root, text="Choose Image & Process", command=process_steganography).pack()

update_textbox_state()
method_var.set(None)
action_var.set(None)
root.mainloop()