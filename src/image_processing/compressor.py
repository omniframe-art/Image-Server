import os

#integrated into processor.py
def compress_to_binary():

    binary_folder = os.path.dirname(output_path)
    if not os.path.exists(binary_folder):
        os.makedirs(binary_folder)

    # Flip the image
    flipped_image = ImageOps.flip(image)
    flipped_image_path = os.path.join(self.output_folder, "temp_flipped_image.bmp")
    flipped_image.save(flipped_image_path)

    bmp_file_path = flipped_image_path
    input_file_size = os.path.getsize(bmp_file_path)
    print(f"Input BMP file size: {input_file_size} bytes")

    HEADER_SIZE = 118
    WIDTH = 1600
    HEIGHT = 1200
    INPUT_BYTES_PER_ROW = WIDTH  # 1 byte per pixel in the original image
    OUTPUT_BYTES_PER_ROW = WIDTH // 2  # Packing two 4-bit pixels into one byte

    with open(bmp_file_path, 'rb') as bmp_file:
        bmp_file.seek(HEADER_SIZE)  # Skip the BMP header

        with open(output_path, 'wb') as output_file:
            for _ in range(HEIGHT):
                # Read one row of pixel data
                row = bmp_file.read(INPUT_BYTES_PER_ROW)
                if len(row) != INPUT_BYTES_PER_ROW:
                    print("Unexpected row length:", len(row))
                output_row = bytearray(OUTPUT_BYTES_PER_ROW)

                # Process each byte to extract and invert the 4 LSBs
                for i in range(0, INPUT_BYTES_PER_ROW, 2):
                    first_pixel = row[i] & 0x0F
                    second_pixel = row[i + 1] & 0x0F

                    # Combine them into one byte, placing the first_pixel in the high nibble
                    output_row[i // 2] = (second_pixel << 4) | first_pixel

                # Write the processed row to the output file
                output_file.write(output_row)

    # Debug: Check output file size
    output_file_size = os.path.getsize(output_path)
    print(f"Output BIN file size: {output_file_size} bytes")
    print(f"Binary file saved as: {output_path}")

    # Clean up the temporary flipped image
    os.remove(flipped_image_path)