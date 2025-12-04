from paddleocr import PaddleOCR
import logging
import cv2

logging.getLogger("ppocr").setLevel(logging.ERROR)

class PaddleOCREngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PaddleOCREngine, cls).__new__(cls)
            print("Loading PaddleOCR model...")
            # Explicitly set lang and angle classification etc.
            cls._instance.ocr = PaddleOCR(
                use_angle_cls=True,    # Angle classification use karo
                lang='en',             # Language set karo
                enable_mkldnn=True     # Optional, CPU optimization
            )
            print("PaddleOCR model loaded.")
        return cls._instance

    def extract_text(self, image_input):
        try:
            import numpy as np
            from PIL import Image

            try:
                if isinstance(image_input, Image.Image):
                    # Ensure image is RGB (PaddleOCR requires 3 channels)
                    if image_input.mode != 'RGB':
                        image_input = image_input.convert('RGB')
                    img_array = np.array(image_input)
                elif isinstance(image_input, bytes):
                    import io
                    image = Image.open(io.BytesIO(image_input))
                    # Ensure image is RGB
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    img_array = np.array(image)
                else:
                    img_array = image_input
                    # If it's a numpy array, ensure it has 3 channels
                    if isinstance(img_array, np.ndarray) and len(img_array.shape) == 2:
                        # Convert grayscale to RGB
                        img_array = cv2.cvtColor(img_array, cv2.COLOR_GRAY2RGB)
            except Exception as e:
                raise

            result = self.ocr.ocr(img_array)

            extracted_text = []
            if isinstance(result, list) and len(result) > 0:
                for ocr_result in result:
                    if not ocr_result or not isinstance(ocr_result, dict):
                        continue
                    
                    # Extract text from 'rec_texts' key
                    if 'rec_texts' in ocr_result:
                        texts = ocr_result['rec_texts']
                        if isinstance(texts, list):
                            extracted_text.extend([str(t) for t in texts if t])
            
            return "\n".join(extracted_text)

        except Exception as e:
            print(f"PaddleOCR extraction failed: {e}")
            return ""

ocr_engine = PaddleOCREngine()
