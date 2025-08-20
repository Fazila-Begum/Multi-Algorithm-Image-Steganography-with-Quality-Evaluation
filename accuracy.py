import cv2
import numpy as np
import os
import pandas as pd
from skimage.metrics import structural_similarity as ssim
import matplotlib.pyplot as plt
from tqdm import tqdm
import hashlib
#with open('message.txt', 'r') as file:
 #   secret_message = file.read()
with open('message.txt', 'r', encoding='utf-8') as file:
    secret_message = file.read()

#Convert message to binary format
def message_to_binary(message):
    return ''.join(format(ord(c), '08b') for c in message)
#LSB (Least Significant Bit)
def apply_lsb(image, message_binary):
    data_index = 0
    stego_image = image.copy()
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            for channel in range(3):  
                if data_index < len(message_binary):
                    stego_image[i, j, channel] &= 0xFE  
                    stego_image[i, j, channel] |= int(message_binary[data_index])  
                    data_index += 1
    return stego_image
#Get bit planes of an image
def get_bit_planes(image):
    bit_planes = []
    for i in range(8):#for 8 bits
        bit_planes.append((image >> i) & 1)
    return bit_planes
#Calculate the complexity
def calculate_complexity(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(sobel_x, sobel_y)
    return magnitude
#Bit-Plane Complexity Segmentation
def apply_bpcs(image, message_binary):
    bit_planes = get_bit_planes(image)
    complexity_map = calculate_complexity(image)
    complexity_map = (complexity_map - complexity_map.min()) / (complexity_map.max() - complexity_map.min())
    data_index = 0
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            for channel in range(3):
                if data_index < len(message_binary):
                    if complexity_map[i, j] > 0.2: 
                        bit_planes[channel][i, j] = int(message_binary[data_index])
                        data_index += 1
    stego_image = np.zeros_like(image)
    for i in range(8):
        stego_image += bit_planes[i] << i
    return stego_image
#A simple XOR encryption method to make the message more secure
def encrypt_message(message, key=123):
    encrypted_message = ''.join([chr(ord(c) ^ key) for c in message])
    return encrypted_message
#CSSIS(Choas based spread spectrum Image Steganography)
def apply_cssis(image, message_binary, key=123):
    encrypted_message = encrypt_message(message_binary, key)
    encrypted_message_binary = ''.join(format(ord(c), '08b') for c in encrypted_message) 
    stego_image = image.copy()
    data_index = 0
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            for channel in range(3):
                if data_index < len(encrypted_message_binary):
                    stego_image[i, j, channel] &= 0xFE  # Clear LSB
                    stego_image[i, j, channel] |= int(encrypted_message_binary[data_index])
                    data_index += 1
    return stego_image
#permutation key
def generate_permutation_key(image, message):
    hash_object = hashlib.sha256(message.encode())
    seed = int(hash_object.hexdigest(), 16) % (2**32)  
    np.random.seed(seed)  
    flat_image = image.flatten()
    key = np.random.permutation(len(flat_image))
    return key, flat_image
#Permutation Steganography(Shuffling pixels with a deterministic key)
def apply_permutation(image, message_binary):
    key, flat_image = generate_permutation_key(image, message_binary)
    stego_flat = flat_image.copy()
    data_index = 0
    for i in range(len(key)):
        if data_index < len(message_binary):
            idx = key[i]
            stego_flat[idx] = (stego_flat[idx] & ~1) | int(message_binary[data_index])
            data_index += 1
    stego_image = stego_flat.reshape(image.shape)
    return stego_image
#Calculate PSNR(Peak Signal-to-Noise Ratio)
def calculate_psnr(original, stego):
    mse = np.mean((original - stego) ** 2)
    if mse == 0:
        return 100
    max_pixel = 255.0
    return 10 * np.log10((max_pixel ** 2) / mse)
#Calculate SSIM(Structural Similarity Index)
def calculate_ssim(original, stego):
    original_gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
    stego_gray = cv2.cvtColor(stego, cv2.COLOR_BGR2GRAY)
    return ssim(original_gray, stego_gray)
#Histogram difference(correlation measure)
def histogram_diff(original, stego):
    hist1 = cv2.calcHist([original], [0], None, [256], [0, 256])
    hist2 = cv2.calcHist([stego], [0], None, [256], [0, 256])
    diff = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    return 1 - diff 
#Label distraction
def label_distraction(psnr, ssim_score, hist_diff):
    return 1 if psnr < 30 or ssim_score < 0.85 or hist_diff > 0.2 else 0
methods = {
    "LSB": apply_lsb,
    "BPCS": apply_bpcs,
    "CSSIS": apply_cssis,
    "Permutation": apply_permutation
}
data = []
input_folder = "images1/" 
#Convert message to binary
message_binary = message_to_binary(secret_message)      
#Process each image
for img_name in tqdm(os.listdir(input_folder)):
    img_path = os.path.join(input_folder, img_name)
    original = cv2.imread(img_path)
    if original is None:
        print(f"Error loading image: {img_path}")
        continue
    for method_name, method_func in methods.items():
        stego = method_func(original, message_binary)
        stego = cv2.resize(stego, (original.shape[1], original.shape[0]))
        psnr_val = calculate_psnr(original, stego)
        ssim_val = calculate_ssim(original, stego)
        hist_diff_val = histogram_diff(original, stego)
        distraction = label_distraction(psnr_val, ssim_val, hist_diff_val)
        data.append([img_name, method_name, psnr_val, ssim_val, hist_diff_val, distraction])
#Save the results to CSV
columns = ["image_name", "method", "psnr", "ssim", "hist_diff", "distraction"]
df = pd.DataFrame(data, columns=columns)
df.to_csv("stego_distraction_results.csv", index=False)
print("Distraction analysis completed and saved to CSV.")
#Calculate accuracy per method
print("\nAccuracy per steganography method:")
sum=0
accuracy_data = []
for method in df['method'].unique():
    method_df = df[df['method'] == method]
    total = len(method_df)
    correct = len(method_df[method_df['distraction'] == 0])
    accuracy = correct / total * 100
    accuracy_data.append([method, accuracy])
    sum+=accuracy
    print(f"{method}: {accuracy:.2f}% accurate (distraction not visible)")
print("Overall accuracy: ",(sum/4))
#visualizing 
import seaborn as sns
accuracy_df = pd.DataFrame(accuracy_data, columns=["Method", "Accuracy (%)"])
plt.figure(figsize=(8, 6))
sns.barplot(x="Method", y="Accuracy (%)", data=accuracy_df, palette="viridis")
plt.title("Accuracy of Steganography Methods\n(Distraction = PSNR + SSIM + Histogram)")
plt.ylabel("Accuracy (%)")
plt.ylim(0, 110)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.show()