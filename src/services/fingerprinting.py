import cv2
import imagehash
from PIL import Image
import numpy as np
import io

class FingerprintService:
    @staticmethod
    def generate_image_hash(image_bytes: bytes) -> str:
        """Generates a perceptual hash for an image."""
        image = Image.open(io.BytesIO(image_bytes))
        # Using PHash (Perceptual Hash) which is robust to resizing and minor edits
        phash = imagehash.phash(image)
        return str(phash)

    @staticmethod
    def generate_video_fingerprint(video_path: str) -> list[str]:
        """Generates fingerprints for a video by hashing keyframes."""
        cap = cv2.VideoCapture(video_path)
        hashes = []
        fps = cap.get(cv2.CAP_PROP_FPS)
        interval = int(fps)  # Extract one frame per second
        
        count = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            if count % interval == 0:
                # Convert OpenCV frame (BGR) to PIL Image (RGB)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(rgb_frame)
                hashes.append(str(imagehash.phash(pil_img)))
            
            count += 1
            
        cap.release()
        return hashes

    @staticmethod
    def compare_hashes(hash1: str, hash2: str) -> int:
        """Returns the Hamming distance between two hashes."""
        h1 = imagehash.hex_to_hash(hash1)
        h2 = imagehash.hex_to_hash(hash2)
        return h1 - h2
