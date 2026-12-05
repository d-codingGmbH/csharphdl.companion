"""EX-087: Independent binary arithmetic oracle; not a SystemVerilog engine."""

def source_signed_byte_as_target_bits(bits):
    # Independent oracle: interpret a byte as signed, then encode modulo 2^16.
    value = int.from_bytes(bytes([bits]), byteorder='big', signed=True)
    return value % (1 << 16)

def candidate_sign_extension(bits):
    # Candidate: replicate the source sign bit into the new upper byte.
    return bits | (0xFF00 if bits & 0x80 else 0)

def candidate_zero_extension(bits):
    return bits

for byte in range(256):
    assert candidate_sign_extension(byte) == source_signed_byte_as_target_bits(byte)
assert sum(candidate_zero_extension(b) != source_signed_byte_as_target_bits(b)
           for b in range(256)) == 128
assert source_signed_byte_as_target_bits(0xFF) == 0xFFFF
assert candidate_zero_extension(0xFF) == 0x00FF
assert int.from_bytes(b'\xff', 'big', signed=True) < 1
assert not (0xFF < 1)  # both values interpreted as unsigned bytes
# EX-087 explicitly fixes addition width before extension, not SV context rules.
assert ((0xFF + 0x01) & 0xFF) == 0x00
assert (0x00FF + 0x0001) & 0xFFFF == 0x0100
assert (0xFFFF + 0x0001) & 0xFFFF == 0x0000
print('EX-087: 256 sign extensions checked; zero extension fails for 128 bytes.')
print('Fixed-width addition and signed/unsigned FF versus 01 checks passed.')
print('Host arithmetic only; no SystemVerilog or C# HDL execution.')
