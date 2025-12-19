"""
Storage layer for AI03 system using SQLite for self-contained persistence
"""

import sqlite3
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from contextlib import contextmanager


class FactStorage:
    """SQLite-based storage for documents and extracted facts"""
    
    def __init__(self, db_path: str = "ai03_data.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Documents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    metadata TEXT
                )
            """)
            
            # Facts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS facts (
                    claim_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    claim_text TEXT NOT NULL,
                    claim_type TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    predicate TEXT NOT NULL,
                    object TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    extracted_at TEXT NOT NULL,
                    source_hash TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents (document_id)
                )
            """)
            
            # Indexes for performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_facts_document 
                ON facts(document_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_facts_type 
                ON facts(claim_type)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_facts_subject 
                ON facts(subject)
            """)
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def store_document(self, document_id: str, content: str, 
                      content_hash: str, created_at: str,
                      metadata: Optional[Dict[str, Any]] = None):
        """Store a raw content document"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO documents 
                (document_id, content, content_hash, created_at, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                document_id,
                content,
                content_hash,
                created_at,
                json.dumps(metadata) if metadata else None
            ))
            conn.commit()
    
    def store_facts(self, facts: List[Dict[str, Any]]):
        """Store extracted facts"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            for fact in facts:
                cursor.execute("""
                    INSERT OR REPLACE INTO facts
                    (claim_id, document_id, claim_text, claim_type, 
                     subject, predicate, object, evidence, extracted_at, source_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    fact['claim_id'],
                    fact['evidence'][0]['source_document_id'],
                    fact['claim_text'],
                    fact['claim_type'],
                    fact['subject'],
                    fact['predicate'],
                    fact['object'],
                    json.dumps(fact['evidence']),
                    fact['extracted_at'],
                    fact['source_hash']
                ))
            
            conn.commit()
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a document by ID"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM documents WHERE document_id = ?
            """, (document_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'document_id': row['document_id'],
                    'content': row['content'],
                    'content_hash': row['content_hash'],
                    'created_at': row['created_at'],
                    'metadata': json.loads(row['metadata']) if row['metadata'] else None
                }
            return None
    
    def get_facts_by_document(self, document_id: str) -> List[Dict[str, Any]]:
        """Get all facts extracted from a document"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM facts WHERE document_id = ?
                ORDER BY claim_id
            """, (document_id,))
            
            return [self._row_to_fact(row) for row in cursor.fetchall()]
    
    def get_all_facts(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all facts with optional limit"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM facts 
                ORDER BY extracted_at DESC
                LIMIT ?
            """, (limit,))
            
            return [self._row_to_fact(row) for row in cursor.fetchall()]
    
    def search_facts(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search facts by text query"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            search_pattern = f"%{query}%"
            cursor.execute("""
                SELECT * FROM facts 
                WHERE claim_text LIKE ? OR subject LIKE ? OR object LIKE ?
                ORDER BY extracted_at DESC
                LIMIT ?
            """, (search_pattern, search_pattern, search_pattern, limit))
            
            return [self._row_to_fact(row) for row in cursor.fetchall()]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get system statistics"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) as count FROM documents")
            doc_count = cursor.fetchone()['count']
            
            cursor.execute("SELECT COUNT(*) as count FROM facts")
            fact_count = cursor.fetchone()['count']
            
            cursor.execute("""
                SELECT claim_type, COUNT(*) as count 
                FROM facts 
                GROUP BY claim_type
                ORDER BY count DESC
            """)
            fact_types = [
                {'type': row['claim_type'], 'count': row['count']}
                for row in cursor.fetchall()
            ]
            
            return {
                'total_documents': doc_count,
                'total_facts': fact_count,
                'facts_by_type': fact_types
            }
    
    @staticmethod
    def _row_to_fact(row) -> Dict[str, Any]:
        """Convert database row to fact dictionary"""
        return {
            'claim_id': row['claim_id'],
            'claim_text': row['claim_text'],
            'claim_type': row['claim_type'],
            'subject': row['subject'],
            'predicate': row['predicate'],
            'object': row['object'],
            'evidence': json.loads(row['evidence']),
            'extracted_at': row['extracted_at'],
            'source_hash': row['source_hash']
        }
