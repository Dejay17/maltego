import os
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

class AuraForensicAnalyzer:
    """
    Aura Digital Forensics
    Natively extracts EXIF metadata and analyzes image formats.
    """
    
    @staticmethod
    def analyze_image(filepath: str):
        if not os.path.exists(filepath):
            return {"error": "File not found"}
            
        metrics = []
        try:
            img = Image.open(filepath)
            info = img.info
            
            metrics.append({"key": "Format", "val": img.format})
            metrics.append({"key": "Dimensions", "val": f"{img.size[0]}x{img.size[1]}"})
            metrics.append({"key": "Mode", "val": img.mode})
            
            # EXIF extraction
            exif_data = img.getexif()
            if exif_data:
                for tag_id in exif_data:
                    tag = TAGS.get(tag_id, tag_id)
                    data = exif_data.get(tag_id)
                    if isinstance(data, bytes):
                        try:
                            data = data.decode()
                        except:
                            data = "<binary data>"
                    metrics.append({"key": f"EXIF_{tag}", "val": str(data)})
            else:
                metrics.append({"key": "EXIF", "val": "Stripped or Unavailable"})
                
        except Exception as e:
            metrics.append({"key": "Error", "val": str(e)})
            
        return metrics
