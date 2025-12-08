import boto3
import os
from PIL import Image, ImageOps, ImageEnhance
import numpy as np

class ImageProcessor:
    def __init__(self):
        self.base_filename = ""
        self.original_filename = ""
        self.horizontal = True
        self.invert_flag = False
        self.image = None
        self.original_image = None
        self.s3_client = boto3.client('s3')
        self.bucket_name = 'omniframe-gallery'

        self.brightness = 1.0
        self.contrast = 1.0 
        self.sharpness = 1.0
        self.highlights = 1.0
        self.shadows = 1.0
        self.invert = False

    def load_image(self, file_path):
        try:
            with Image.open(file_path) as img:
                self.original_filename = os.path.basename(file_path)

                self.image = img.copy()
                    
                if self.image.width > self.image.height:
                    pass
                else:
                    self.horizontal = False
                
                self.base_filename = os.path.splitext(os.path.basename(file_path))[0]
                self.original_image = self.image.copy()
                
                return self.image
        except OSError as e:
            print(f"Error loading image: {e}")
            return None

    def dither(self):
        if self.image:
            # Convert image to numpy array for faster processing
            image_array = np.array(self.image, dtype=np.float32)
            height, width = image_array.shape

            # Normalize pixel values to [0, 15] for 16 shades of gray
            image_array = np.round(image_array / 16)

            for y in range(height):
                for x in range(width):
                    old_pixel = image_array[y, x]
                    new_pixel = np.round(old_pixel)
                    image_array[y, x] = new_pixel
                    quant_error = old_pixel - new_pixel

                    if x < width - 1:
                        image_array[y, x + 1] += quant_error * 7 / 16
                    if x > 0 and y < height - 1:
                        image_array[y + 1, x - 1] += quant_error * 3 / 16
                    if y < height - 1:
                        image_array[y + 1, x] += quant_error * 5 / 16
                    if x < width - 1 and y < height - 1:
                        image_array[y + 1, x + 1] += quant_error * 1 / 16

            # Scale back to [0, 255] and clip values
            image_array = np.clip(image_array * 16, 0, 255).astype(np.uint8)

            # Convert back to PIL Image
            self.image = Image.fromarray(image_array)

    def apply_adjustments(self, brightness=1.0, contrast=1.0, sharpness=1.0, highlights=1.0, shadows=1.0, invert=False):
        if self.image:
            if self.original_filename.endswith('.bmp'):
                return
            
            self.image = self.original_image.copy()
            self.brightness = brightness
            self.contrast = contrast
            self.sharpness = sharpness
            self.highlights = highlights
            self.shadows = shadows
            self.invert = invert

            # Apply shadows adjustment (affects darker areas more)
            if shadows != 1.0:
                shadow_mask = ImageEnhance.Brightness(self.image).enhance(0.5)
                shadow_enhanced = ImageEnhance.Brightness(self.image).enhance(shadows)
                self.image = Image.blend(self.image, shadow_enhanced, 0.5)

            # Apply highlights adjustment (affects brighter areas more)
            if highlights != 1.0:
                highlight_mask = ImageEnhance.Brightness(self.image).enhance(1.5)
                highlight_enhanced = ImageEnhance.Brightness(self.image).enhance(highlights)
                self.image = Image.blend(self.image, highlight_enhanced, 0.5)

            # Apply other adjustments
            brightness_enhancer = ImageEnhance.Brightness(self.image)
            self.image = brightness_enhancer.enhance(brightness)

            contrast_enhancer = ImageEnhance.Contrast(self.image)
            self.image = contrast_enhancer.enhance(contrast)

            sharpness_enhancer = ImageEnhance.Sharpness(self.image)
            self.image = sharpness_enhancer.enhance(sharpness)

            if invert:
                self.image = ImageOps.invert(self.image)

            self.image = self.image.quantize(colors=16)           

            #FIXME: this works locally but not on EC2
            #self.image = self.image.quantize(colors=16, method=Image.FLOYDSTEINBERG)

        return self.image
    

    def compress_and_save(self, filename):

        if not self.horizontal:
            self.image = self.image.rotate(270, expand=True)
        #needs to be flipped for display driver to read it correctly
        flipped_image = ImageOps.flip(self.image)
        flipped_image_path = f'/tmp/{filename}_flipped.bmp'

        if flipped_image.width == 1200:
            flipped_image = flipped_image.rotate(90)

        flipped_image.save(flipped_image_path)

        #skip header and compress image
        bmp_file_size = os.path.getsize(flipped_image_path)
        header_size = bmp_file_size - 1920000
        print(f"BMP file size: {bmp_file_size} bytes")
        print(f"Calculated header size: {header_size} bytes")

        compressed_image_path = f'/tmp/{filename}_compressed.bin'
        self._compress_bmp_to_bin(flipped_image_path, compressed_image_path, header_size)

        compressed_file_size = os.path.getsize(compressed_image_path)
        print(f"Compressed file size: {compressed_file_size} bytes")

        # Upload to S3
        s3_key = f"{filename}.bin"
        self.s3_client.upload_file(compressed_image_path, self.bucket_name, s3_key)
        print(f"Compressed image uploaded to S3 as {s3_key}")

        os.remove(flipped_image_path)
        os.remove(compressed_image_path)

    def _compress_bmp_to_bin(self, input_path, output_path, header_size):
        WIDTH = 1600
        HEIGHT = 1200
        INPUT_BYTES_PER_ROW = WIDTH  # 1 byte per pixel in the original image
        OUTPUT_BYTES_PER_ROW = WIDTH // 2  # Packing two 4-bit pixels into one byte

        with open(input_path, 'rb') as bmp_file:
            bmp_file.seek(header_size) 

            with open(output_path, 'wb') as output_file:
                #compress one row at a time
                for _ in range(HEIGHT):
                    row = bmp_file.read(INPUT_BYTES_PER_ROW)
                    output_row = bytearray(OUTPUT_BYTES_PER_ROW)

                    for i in range(0, INPUT_BYTES_PER_ROW, 2):
                        if self.original_filename.endswith('.bmp'):
                            first_pixel = row[i] >> 4
                            second_pixel = row[i + 1] >> 4
                        else:    
                            first_pixel = row[i] & 0x0F
                            second_pixel = row[i + 1] & 0x0F
                        
                            first_pixel = 0x0F - first_pixel
                            second_pixel = 0x0F - second_pixel

                        output_row[i // 2] = (second_pixel << 4) | first_pixel

                    output_file.write(output_row)

        print(f"Compressed BIN file saved as: {output_path}")

    def process_cropped_image(self):
        if self.image:
            self.image = self.image.convert('L')
            
            if self.horizontal:
                target_size = (1600, 1200)
            else:
                target_size = (1200, 1600)
                
            self.image = ImageOps.fit(self.image, target_size, Image.LANCZOS)
            self.original_image = self.image.copy()
            
            self.apply_adjustments()
            
            return self.image
        return None

