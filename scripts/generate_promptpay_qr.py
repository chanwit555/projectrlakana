import sys
import binascii
import qrcode
import base64


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


# Original payload from the user
payload = '00020101021129370016A000000677010111011300666236460405802TH54041.0053037646304AC6Bเอาหรัสไปใหม่ เบอร 0623646040 หรัสปชช 1669900502291'

# Find the CRC tag '6304'
idx = payload.find('6304')
if idx == -1:
    print('ERROR: no 6304 tag found in payload', file=sys.stderr)
    sys.exit(2)

prefix = payload[:idx+4]  # include '6304'
# Ensure prefix is ASCII-encodable
try:
    data = prefix.encode('ascii') + b'0000'
except UnicodeEncodeError:
    print('ERROR: prefix contains non-ascii characters; cannot compute CRC', file=sys.stderr)
    sys.exit(3)

crc = crc16_ccitt(data)
crc_hex = format(crc, '04X')
corrected = prefix + crc_hex

# Generate QR image
img = qrcode.make(corrected)
out_path = 'c:/sadfcdcfsa/myproject/promptpay_fixed.png'
img.save(out_path)

# Print results
print('CORRECTED_PAYLOAD_BEGIN')
print(corrected)
print('CORRECTED_PAYLOAD_END')
print('SAVED_PATH:', out_path)
# Print base64 encoded small preview
with open(out_path, 'rb') as f:
    b = f.read()
    b64 = base64.b64encode(b).decode('ascii')
print('IMAGE_BASE64_BEGIN')
print(b64)
print('IMAGE_BASE64_END')
