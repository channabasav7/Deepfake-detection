import httpx
import tempfile
import os
from typing import Tuple, Optional
from fastapi import HTTPException
import mimetypes

class MediaDownloader:
    """Service to download media files from URLs."""
    
    @staticmethod
    async def download_media(url: str, max_size_mb: int = 100) -> Tuple[bytes, str, str]:
        """
        Downloads media from a URL.
        
        Returns:
            Tuple of (content_bytes, content_type, filename)
        """
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                # First, make a HEAD request to check content type and size
                try:
                    head_response = await client.head(url)
                    content_type = head_response.headers.get("content-type", "")
                    content_length = head_response.headers.get("content-length")
                    
                    if content_length:
                        size_mb = int(content_length) / (1024 * 1024)
                        if size_mb > max_size_mb:
                            raise HTTPException(
                                status_code=413,
                                detail=f"File too large: {size_mb:.2f}MB (max: {max_size_mb}MB)"
                            )
                    
                    # If HEAD doesn't work, proceed with GET
                    if not content_type or content_type == "text/html":
                        response = await client.get(url)
                    else:
                        response = await client.get(url)
                except httpx.HTTPError:
                    # If HEAD fails, try GET
                    response = await client.get(url)
                
                response.raise_for_status()
                
                # Check content type
                content_type = response.headers.get("content-type", "")
                if not content_type:
                    # Try to guess from URL
                    content_type, _ = mimetypes.guess_type(url)
                    content_type = content_type or "application/octet-stream"
                
                # Validate media type
                if not (content_type.startswith("image/") or content_type.startswith("video/")):
                    raise HTTPException(
                        status_code=400,
                        detail=f"URL does not point to an image or video. Content-Type: {content_type}"
                    )
                
                # Check size
                content = response.content
                size_mb = len(content) / (1024 * 1024)
                if size_mb > max_size_mb:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large: {size_mb:.2f}MB (max: {max_size_mb}MB)"
                    )
                
                # Extract filename from URL or Content-Disposition header
                filename = None
                content_disposition = response.headers.get("content-disposition", "")
                if content_disposition:
                    # Parse Content-Disposition: attachment; filename="example.jpg"
                    if "filename=" in content_disposition:
                        filename = content_disposition.split("filename=")[1].strip('"\'')
                
                if not filename:
                    # Extract from URL
                    filename = url.split("/")[-1].split("?")[0]
                    if not filename or "." not in filename:
                        # Generate default filename based on content type
                        ext = mimetypes.guess_extension(content_type) or ".bin"
                        filename = f"media{ext}"
                
                return content, content_type, filename
                
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Failed to download media: HTTP {e.response.status_code}"
            )
        except httpx.TimeoutException:
            raise HTTPException(status_code=408, detail="Request timeout while downloading media")
        except httpx.RequestError as e:
            raise HTTPException(status_code=400, detail=f"Failed to download media: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error downloading media: {str(e)}")
    
    @staticmethod
    def save_to_temp_file(content: bytes, suffix: str = "") -> str:
        """Saves content to a temporary file and returns the path."""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        temp_file.write(content)
        temp_file.close()
        return temp_file.name

