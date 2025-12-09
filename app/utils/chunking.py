"""
Text chunking utilities for document processing
"""
from typing import List, Tuple
import tiktoken

from app.core.logging import get_logger

logger = get_logger(__name__)


class TextChunker:
    """Chunk text into overlapping segments for embedding"""
    
    def __init__(
        self,
        chunk_size: int = 500,
        overlap: int = 50,
        encoding_name: str = "cl100k_base"
    ):
        """
        Initialize text chunker
        
        Args:
            chunk_size: Target size for each chunk in tokens
            overlap: Number of tokens to overlap between chunks
            encoding_name: Tiktoken encoding to use
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.encoding = tiktoken.get_encoding(encoding_name)
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        return len(self.encoding.encode(text))
    
    def chunk_text(
        self,
        text: str,
        preserve_paragraphs: bool = True
    ) -> List[Tuple[str, int, int]]:
        """
        Chunk text into overlapping segments
        
        Args:
            text: Text to chunk
            preserve_paragraphs: Try to split on paragraph boundaries
            
        Returns:
            List of tuples: (chunk_text, start_char, end_char)
        """
        if not text or not text.strip():
            return []
        
        # Encode entire text to tokens
        tokens = self.encoding.encode(text)
        total_tokens = len(tokens)
        
        logger.info(
            "chunking_started",
            text_length=len(text),
            total_tokens=total_tokens,
            chunk_size=self.chunk_size,
            overlap=self.overlap,
        )
        
        chunks = []
        start_idx = 0
        
        while start_idx < total_tokens:
            # Calculate end index for this chunk
            end_idx = min(start_idx + self.chunk_size, total_tokens)
            
            # Extract token slice
            chunk_tokens = tokens[start_idx:end_idx]
            
            # Decode back to text
            chunk_text = self.encoding.decode(chunk_tokens)
            
            # Find character positions in original text
            # This is approximate since tokenization isn't perfectly reversible
            start_char = self._find_char_position(text, tokens, start_idx)
            end_char = self._find_char_position(text, tokens, end_idx)
            
            chunks.append((chunk_text, start_char, end_char))
            
            # Move to next chunk with overlap
            if end_idx >= total_tokens:
                break
            start_idx = end_idx - self.overlap
        
        logger.info(
            "chunking_completed",
            num_chunks=len(chunks),
            avg_chunk_length=sum(len(c[0]) for c in chunks) // len(chunks) if chunks else 0,
        )
        
        return chunks
    
    def _find_char_position(
        self,
        text: str,
        tokens: List[int],
        token_idx: int
    ) -> int:
        """
        Find approximate character position for a token index
        
        This is a best-effort approximation since token boundaries
        don't always align perfectly with character boundaries.
        """
        if token_idx == 0:
            return 0
        if token_idx >= len(tokens):
            return len(text)
        
        # Decode text up to this token
        decoded = self.encoding.decode(tokens[:token_idx])
        return len(decoded)
    
    def chunk_by_paragraphs(
        self,
        text: str,
        min_chunk_tokens: int = 100
    ) -> List[Tuple[str, int, int]]:
        """
        Chunk text by paragraphs, combining small ones
        
        Args:
            text: Text to chunk
            min_chunk_tokens: Minimum tokens for a chunk
            
        Returns:
            List of tuples: (chunk_text, start_char, end_char)
        """
        # Split into paragraphs
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = []
        current_tokens = 0
        start_char = 0
        
        for para in paragraphs:
            if not para.strip():
                continue
            
            para_tokens = self.count_tokens(para)
            
            # If paragraph alone exceeds chunk size, split it
            if para_tokens > self.chunk_size:
                # First, add accumulated chunk if any
                if current_chunk:
                    chunk_text = '\n\n'.join(current_chunk)
                    end_char = start_char + len(chunk_text)
                    chunks.append((chunk_text, start_char, end_char))
                    start_char = end_char + 2  # +2 for \n\n
                    current_chunk = []
                    current_tokens = 0
                
                # Then split large paragraph
                para_chunks = self.chunk_text(para, preserve_paragraphs=False)
                for chunk, _, _ in para_chunks:
                    end_char = start_char + len(chunk)
                    chunks.append((chunk, start_char, end_char))
                    start_char = end_char + 2
            
            # If adding this paragraph exceeds chunk size, start new chunk
            elif current_tokens + para_tokens > self.chunk_size and current_chunk:
                chunk_text = '\n\n'.join(current_chunk)
                end_char = start_char + len(chunk_text)
                chunks.append((chunk_text, start_char, end_char))
                start_char = end_char + 2
                current_chunk = [para]
                current_tokens = para_tokens
            
            # Otherwise, add to current chunk
            else:
                current_chunk.append(para)
                current_tokens += para_tokens
        
        # Add final chunk if any
        if current_chunk:
            chunk_text = '\n\n'.join(current_chunk)
            end_char = start_char + len(chunk_text)
            chunks.append((chunk_text, start_char, end_char))
        
        logger.info(
            "paragraph_chunking_completed",
            num_chunks=len(chunks),
            total_paragraphs=len(paragraphs),
        )
        
        return chunks


# Singleton instance
_chunker = None


def get_chunker(
    chunk_size: int = 500,
    overlap: int = 50
) -> TextChunker:
    """Get or create text chunker singleton"""
    global _chunker
    if _chunker is None or _chunker.chunk_size != chunk_size or _chunker.overlap != overlap:
        _chunker = TextChunker(chunk_size=chunk_size, overlap=overlap)
    return _chunker
