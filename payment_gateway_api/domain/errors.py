class AcquiringBankError(Exception):
    """The bank gave no usable answer (unreachable, timeout, error, invalid reply)."""
