"""
AI03 - Fact Extraction & Evidence Harvesting System

Core extraction engine that processes raw content and extracts structured facts
with full provenance tracking.
"""

import hashlib
import re
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class Evidence:
    """Evidence snippet with exact source location"""
    snippet: str
    source_start: int
    source_end: int
    source_document_id: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FactClaim:
    """Structured fact claim with provenance"""
    claim_id: str
    claim_text: str
    claim_type: str
    subject: str
    predicate: str
    object: str
    evidence: List[Evidence]
    extracted_at: str
    source_hash: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'evidence': [e.to_dict() for e in self.evidence]
        }


class DeterministicFactExtractor:
    """
    Deterministic fact extraction engine using rule-based patterns.
    
    Guarantees:
    - Same input always produces identical output
    - Full provenance for every claim
    - No external dependencies or API calls
    """
    
    # Deterministic extraction patterns
    PATTERNS = [
        {
            'name': 'founding',
            'pattern': r'(\b[A-Z][A-Za-z\s&]+?(?:\s+Inc\.|\s+LLC|\s+Corp\.)?)\s+(?:was\s+)?founded\s+(?:in\s+)?(\d{4})',
            'type': 'FOUNDING_EVENT',
            'extractor': 'extract_founding'
        },
        {
            'name': 'location',
            'pattern': r'((?:The\s+)?[A-Z][A-Za-z\s&\.]+?)(?:\s+is)?\s+located\s+in\s+([A-Z][A-Za-z\s,]+)',
            'type': 'LOCATION',
            'extractor': 'extract_location'
        },
        {
            'name': 'person_role',
            'pattern': r'(\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)\s+(?:is|was)\s+(?:a|an|the\s+)?((?i)CEO|CTO|CFO|founder|president|director|engineer|scientist|author|artist|manager|lead)(?:\s+of\s+([A-Z][A-Za-z\s&\.]+))?',
            'type': 'PERSON_ROLE',
            'extractor': 'extract_person_role'
        },
        {
            'name': 'acquisition',
            'pattern': r'(\b[A-Z][A-Za-z\s&\.]+?)\s+acquired\s+([A-Z][A-Za-z\s&\.]+?)\s+(?:for\s+\$?([\d\.]+\s*(?:billion|million)))?',
            'type': 'ACQUISITION',
            'extractor': 'extract_acquisition'
        },
        {
            'name': 'birth_year',
            'pattern': r'(\b[A-Z][a-z]+\s+[A-Z][a-z]+)\s+(?:was\s+)?born\s+(?:in\s+)?(\d{4})',
            'type': 'BIRTH_YEAR',
            'extractor': 'extract_birth'
        },
        {
            'name': 'product_release',
            'pattern': r'(\b[A-Z][A-Za-z\s&\.]+?)\s+(?:released|launched)\s+(?:its\s+|the\s+)?([A-Za-z][A-Za-z\s0-9]+?)\s+(?:in\s+)?(\d{4})',
            'type': 'PRODUCT_RELEASE',
            'extractor': 'extract_product_release'
        }
    ]
    
    def __init__(self):
        """Initialize the extractor with compiled patterns for efficiency"""
        self.compiled_patterns = [
            {**p, 'regex': re.compile(p['pattern'])} 
            for p in self.PATTERNS
        ]
    
    def extract_facts(self, content: str, document_id: str, extracted_at: Optional[str] = None) -> List[FactClaim]:
        """
        Extract all facts from content with full provenance.
        
        Args:
            content: Raw text content to process
            document_id: Unique identifier for the source document
            extracted_at: Optional timestamp (defaults to current UTC time)
            
        Returns:
            List of FactClaim objects with evidence
        """
        # Generate deterministic hash of source content
        source_hash = self._compute_hash(content)
        if extracted_at is None:
            extracted_at = datetime.utcnow().isoformat()
        
        facts = []
        
        for pattern_def in self.compiled_patterns:
            matches = pattern_def['regex'].finditer(content)
            
            for match in matches:
                # Extract using specific handler
                extractor_method = getattr(self, pattern_def['extractor'])
                fact = extractor_method(
                    match, 
                    content, 
                    document_id, 
                    source_hash, 
                    extracted_at,
                    pattern_def['type']
                )
                if fact:
                    facts.append(fact)
        
        # Sort facts by position for deterministic ordering
        facts.sort(key=lambda f: f.evidence[0].source_start)
        
        return facts
    
    def extract_founding(self, match, content: str, doc_id: str, 
                        source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract founding event facts"""
        subject = match.group(1).strip()
        year = match.group(2).strip()
        
        claim_text = f"{subject} was founded in {year}"
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=subject,
            predicate="founded_in",
            object=year,
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def extract_location(self, match, content: str, doc_id: str,
                        source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract location facts"""
        subject = match.group(1).strip()
        location = match.group(2).strip()
        
        claim_text = f"{subject} is located in {location}"
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=subject,
            predicate="located_in",
            object=location,
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def extract_person_role(self, match, content: str, doc_id: str,
                           source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract person role facts"""
        person = match.group(1).strip()
        role = match.group(2).strip()
        organization = match.group(3).strip() if match.group(3) else None
        
        if organization:
            claim_text = f"{person} is {role} of {organization}"
            obj = f"{role} of {organization}"
        else:
            claim_text = f"{person} is {role}"
            obj = role
        
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=person,
            predicate="has_role",
            object=obj,
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def extract_acquisition(self, match, content: str, doc_id: str,
                           source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract acquisition facts"""
        acquirer = match.group(1).strip()
        acquired = match.group(2).strip()
        amount = match.group(3).strip() if match.group(3) else "undisclosed"
        
        claim_text = f"{acquirer} acquired {acquired}"
        if amount != "undisclosed":
            claim_text += f" for ${amount}"
        
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=acquirer,
            predicate="acquired",
            object=f"{acquired} ({amount})",
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def extract_birth(self, match, content: str, doc_id: str,
                     source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract birth year facts"""
        person = match.group(1).strip()
        year = match.group(2).strip()
        
        claim_text = f"{person} was born in {year}"
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=person,
            predicate="born_in",
            object=year,
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def extract_product_release(self, match, content: str, doc_id: str,
                               source_hash: str, extracted_at: str, claim_type: str) -> FactClaim:
        """Extract product release facts"""
        company = match.group(1).strip()
        product = match.group(2).strip()
        year = match.group(3).strip()
        
        claim_text = f"{company} released {product} in {year}"
        evidence = self._create_evidence(match, content, doc_id)
        claim_id = self._compute_hash(f"{claim_text}|{evidence.source_start}|{doc_id}")
        
        return FactClaim(
            claim_id=claim_id,
            claim_text=claim_text,
            claim_type=claim_type,
            subject=company,
            predicate="released",
            object=f"{product} ({year})",
            evidence=[evidence],
            extracted_at=extracted_at,
            source_hash=source_hash
        )
    
    def _create_evidence(self, match, content: str, doc_id: str) -> Evidence:
        """Create evidence object with exact source location"""
        start = match.start()
        end = match.end()
        
        # Expand to sentence boundaries for better context
        snippet_start = max(0, content.rfind('.', 0, start) + 1)
        snippet_end = content.find('.', end)
        if snippet_end == -1:
            snippet_end = len(content)
        else:
            snippet_end += 1
        
        snippet = content[snippet_start:snippet_end].strip()
        
        return Evidence(
            snippet=snippet,
            source_start=start,
            source_end=end,
            source_document_id=doc_id
        )
    
    @staticmethod
    def _compute_hash(text: str) -> str:
        """Compute deterministic SHA-256 hash"""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
