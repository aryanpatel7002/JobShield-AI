"""Optional offline PDF signature verification against operator-provided roots."""

import os
from io import BytesIO


def verify_signatures(data: bytes, fallback: str) -> str:
    roots = os.getenv("JOBSHIELD_TRUST_ROOTS")
    if not roots:
        return fallback
    try:
        from pyhanko.pdf_utils.reader import PdfFileReader
        from pyhanko.sign.validation import validate_pdf_signature
        from pyhanko.sign.validation.status import SignatureCoverageLevel
        from pyhanko.keys import load_certs_from_pemder
        from pyhanko_certvalidator import ValidationContext

        reader = PdfFileReader(BytesIO(data))
        signatures = reader.embedded_regular_signatures
        if not signatures:
            return "Signature field present. No embedded signer certificate validated."
        context = ValidationContext(
            trust_roots=list(load_certs_from_pemder([roots])),
            allow_fetching=False,
            revocation_mode="soft-fail",
        )
        for sig in signatures:
            status = validate_pdf_signature(
                sig, signer_validation_context=context, ts_validation_context=context
            )
            if not status.bottom_line or status.coverage != SignatureCoverageLevel.ENTIRE_FILE:
                return "Signature unverified. Check certificate trust and later document revisions."
        return "Digital signature validated against local roots. Revocation status and hiring authority unconfirmed."
    except Exception:
        # Malformed signatures or unavailable trust material must never promote an offer.
        return fallback
