"""Create an attention-preserving, mixed-precision GGUF from Qwen's pinned 0.6B Q8_0."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import gguf

BASE_SHA256 = "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
QUANT = gguf.GGMLQuantizationType
FILE_TYPE = gguf.Keys.General.FILE_TYPE


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def metadata_hash(reader):
    # Each part is the original GGUF wire encoding, including array lengths and types.
    digest = hashlib.sha256()
    for name, field in sorted(reader.fields.items()):
        if name != FILE_TYPE and not name.startswith("GGUF."):
            for part in field.parts:
                digest.update(part)
    return digest.hexdigest()


def write_weights(source, destination):
    reader = gguf.GGUFReader(source)
    blocks = reader.get_field("qwen3.block_count").contents()
    targets = {f"blk.{i}.ffn_{projection}.weight"
               for i in range(blocks) for projection in ("down", "gate", "up")}
    writer = gguf.GGUFWriter(destination, "qwen3")
    for key, field in reader.fields.items():
        if key.startswith("GGUF.") or key == gguf.Keys.General.ARCHITECTURE:
            continue
        value = gguf.LlamaFileType.MOSTLY_Q4_0 if key == FILE_TYPE else field.contents()
        subtype = field.types[-1] if field.types[0] == gguf.GGUFValueType.ARRAY else None
        writer.add_key_value(key, value, field.types[0], sub_type=subtype)

    expected = {}
    for tensor in reader.tensors:
        values, kind = tensor.data, tensor.tensor_type
        if tensor.name in targets:
            if kind != QUANT.Q8_0:
                raise ValueError(f"Unexpected source precision for {tensor.name}")
            values = gguf.quantize(gguf.dequantize(values, kind), QUANT.Q4_0)
            kind = QUANT.Q4_0
        writer.add_tensor(tensor.name, values, raw_dtype=kind)
        expected[tensor.name] = (tuple(tensor.shape), kind, hashlib.sha256(values).digest())
    if not targets.issubset(expected):
        raise ValueError("Incomplete feed-forward projection set")
    try:
        writer.write_header_to_file()
        writer.write_kv_data_to_file()
        writer.write_tensors_to_file()
    finally:
        writer.close()
    return expected, targets, metadata_hash(reader)


def build(source, output):
    if output.exists():
        raise FileExistsError(output)
    if file_hash(source) != BASE_SHA256:
        raise ValueError("Source SHA-256 differs from the pinned Qwen checkpoint")
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        temp = Path(staging) / "candidate.gguf"
        expected, targets, metadata = write_weights(source, temp)
        result = gguf.GGUFReader(temp)
        if metadata_hash(result) != metadata or set(expected) != {t.name for t in result.tensors}:
            raise ValueError("GGUF metadata or tensor inventory changed")
        for tensor in result.tensors:
            actual = (tuple(tensor.shape), tensor.tensor_type, hashlib.sha256(tensor.data).digest())
            if actual != expected[tensor.name]:
                raise ValueError(f"Tensor verification failed for {tensor.name}")
        report = {"baselineSHA256": BASE_SHA256, "candidateSHA256": file_hash(temp),
                  "baselineBytes": source.stat().st_size, "candidateBytes": temp.stat().st_size,
                  "ffnWeightsRequantized": len(targets), "tensorsByteIdentical": len(expected) - len(targets),
                  "nonFileTypeMetadataSHA256": metadata}
        os.link(temp, output)  # Publish only a verified file, without replacing an existing destination.
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.baseline, args.candidate), indent=2))
