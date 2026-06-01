import logging
import sys

def setup_logging(level=logging.INFO):
    """
    Configure global logging for IDEXIS.
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Silence noisy libraries
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('tf').setLevel(logging.ERROR)
    
    logger = logging.getLogger("IDEXIS")
    logger.info("Logging System Initialized.")
    return logger
