"""Optional integration test with an ephemeral test signing identity."""

from datetime import datetime, timezone, timedelta
from io import BytesIO
import pymupdf
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from pyhanko.sign import signers
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from src.documents import read_upload
from src.signature import verify_signatures


def test_signature(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Ephemeral test")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(x509.KeyUsage(True, True, False, False, False, False, False, None, None), True)
        .sign(key, hashes.SHA256())
    )
    root = tmp_path / "root.pem"
    root.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    monkeypatch.setenv("JOBSHIELD_TRUST_ROOTS", str(root))
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 50), "Offer of employment")
        writer = IncrementalPdfFileWriter(BytesIO(doc.tobytes()))
    signer = signers.SimpleSigner.load_pkcs12_data(
        pkcs12.serialize_key_and_certificates(b"test", key, cert, None, serialization.NoEncryption()),
        other_certs=[],
        passphrase=None,
    )
    signed = signers.sign_pdf(
        writer, signers.PdfSignatureMetadata(field_name="Approval"), signer=signer
    ).getvalue()
    meta = {}
    read_upload("signed.pdf", signed, meta)
    assert meta["signature"].startswith("Digital signature validated"), meta
    assert verify_signatures(b"broken", "unavailable") == "unavailable"
