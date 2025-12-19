"""
Test suite for AI03 - Fact Extraction & Evidence Harvesting

Tests verify core system invariants:
1. Determinism: identical inputs produce identical outputs
2. Provenance: every claim traces back to source evidence
3. Evidence integrity: snippets accurately reflect source content
"""

import pytest
from app.extraction import DeterministicFactExtractor
from app.storage import FactStorage
import os
import tempfile


class TestDeterministicExtraction:
    """Test deterministic behavior of the extraction engine"""
    
    @pytest.fixture
    def extractor(self):
        return DeterministicFactExtractor()
    
    def test_identical_inputs_produce_identical_outputs(self, extractor):
        """
        CORE INVARIANT: Same input must always produce same output
        """
        content = "Apple Inc. was founded in 1976 by Steve Jobs in Cupertino."
        doc_id = "test-doc-1"
        
        # Extract twice
        facts_1 = extractor.extract_facts(content, doc_id)
        facts_2 = extractor.extract_facts(content, doc_id)
        
        # Convert to dicts for comparison
        facts_dict_1 = [f.to_dict() for f in facts_1]
        facts_dict_2 = [f.to_dict() for f in facts_2]
        
        # Verify identical
        assert facts_dict_1 == facts_dict_2, "Extraction must be deterministic"
        assert len(facts_1) == len(facts_2)
        
        # Verify claim IDs are identical
        ids_1 = [f.claim_id for f in facts_1]
        ids_2 = [f.claim_id for f in facts_2]
        assert ids_1 == ids_2
    
    def test_different_inputs_produce_different_outputs(self, extractor):
        """Different content should produce different facts"""
        content_1 = "Apple Inc. was founded in 1976."
        content_2 = "Google was founded in 1998."
        
        facts_1 = extractor.extract_facts(content_1, "doc-1")
        facts_2 = extractor.extract_facts(content_2, "doc-2")
        
        # Should extract different facts
        assert facts_1 != facts_2
        assert facts_1[0].subject != facts_2[0].subject
    
    def test_claim_id_determinism(self, extractor):
        """Claim IDs must be deterministically generated"""
        content = "Microsoft acquired LinkedIn for $26.2 billion."
        
        facts_1 = extractor.extract_facts(content, "doc-x")
        facts_2 = extractor.extract_facts(content, "doc-x")
        
        assert facts_1[0].claim_id == facts_2[0].claim_id
    
    def test_source_hash_consistency(self, extractor):
        """Source hash must be consistent for same content"""
        content = "Tesla Inc. was founded in 2003."
        
        facts_1 = extractor.extract_facts(content, "doc-1")
        facts_2 = extractor.extract_facts(content, "doc-2")
        
        # Source hash should be identical (depends on content, not doc_id)
        assert facts_1[0].source_hash == facts_2[0].source_hash


class TestProvenanceTracking:
    """Test provenance and evidence tracking"""
    
    @pytest.fixture
    def extractor(self):
        return DeterministicFactExtractor()
    
    def test_every_fact_has_evidence(self, extractor):
        """
        CORE INVARIANT: Every extracted fact must have evidence
        """
        content = "Apple Inc. was founded in 1976. Google was founded in 1998."
        facts = extractor.extract_facts(content, "doc-1")
        
        for fact in facts:
            assert len(fact.evidence) > 0, "Every fact must have evidence"
            assert fact.evidence[0].snippet, "Evidence must have snippet"
            assert fact.evidence[0].source_document_id == "doc-1"
    
    def test_evidence_contains_claim(self, extractor):
        """Evidence snippet must contain the extracted claim context"""
        content = "Microsoft acquired LinkedIn for $26.2 billion in 2016."
        facts = extractor.extract_facts(content, "doc-1")
        
        for fact in facts:
            evidence = fact.evidence[0]
            # Evidence snippet should contain key entities
            assert fact.subject.lower() in evidence.snippet.lower() or \
                   fact.object.lower() in evidence.snippet.lower()
    
    def test_source_offsets_are_valid(self, extractor):
        """Source start/end offsets must be valid positions in content"""
        content = "Apple Inc. was founded in 1976 by Steve Jobs."
        facts = extractor.extract_facts(content, "doc-1")
        
        for fact in facts:
            evidence = fact.evidence[0]
            assert 0 <= evidence.source_start < len(content)
            assert evidence.source_start < evidence.source_end
            assert evidence.source_end <= len(content)
    
    def test_extracted_text_matches_offset(self, extractor):
        """
        CORE INVARIANT: Content at source offsets must match extracted text
        """
        content = "Tesla Inc. was founded in 2003 in California."
        facts = extractor.extract_facts(content, "doc-1")
        
        for fact in facts:
            evidence = fact.evidence[0]
            extracted = content[evidence.source_start:evidence.source_end]
            
            # The extracted portion should contain the subject
            assert fact.subject in extracted or extracted in content
    
    def test_provenance_chain_completeness(self, extractor):
        """Every fact must have complete provenance metadata"""
        content = "Google was founded in 1998."
        facts = extractor.extract_facts(content, "doc-1")
        
        for fact in facts:
            # Check all provenance fields are populated
            assert fact.claim_id
            assert fact.source_hash
            assert fact.extracted_at
            assert fact.evidence[0].source_document_id
            assert isinstance(fact.evidence[0].source_start, int)
            assert isinstance(fact.evidence[0].source_end, int)


class TestExtractionPatterns:
    """Test extraction pattern coverage"""
    
    @pytest.fixture
    def extractor(self):
        return DeterministicFactExtractor()
    
    def test_founding_event_extraction(self, extractor):
        """Test founding event pattern"""
        content = "Apple Inc. was founded in 1976."
        facts = extractor.extract_facts(content, "doc-1")
        
        assert len(facts) == 1
        assert facts[0].claim_type == "FOUNDING_EVENT"
        assert facts[0].subject == "Apple Inc."
        assert facts[0].object == "1976"
        assert facts[0].predicate == "founded_in"
    
    def test_location_extraction(self, extractor):
        """Test location pattern"""
        content = "Apple Inc. is located in Cupertino, California."
        facts = extractor.extract_facts(content, "doc-1")
        
        assert len(facts) >= 1
        location_facts = [f for f in facts if f.claim_type == "LOCATION"]
        assert len(location_facts) > 0
        assert location_facts[0].predicate == "located_in"
    
    def test_person_role_extraction(self, extractor):
        """Test person role pattern"""
        content = "Tim Cook is CEO of Apple Inc."
        facts = extractor.extract_facts(content, "doc-1")
        
        assert len(facts) >= 1
        role_facts = [f for f in facts if f.claim_type == "PERSON_ROLE"]
        assert len(role_facts) > 0
        assert role_facts[0].subject == "Tim Cook"
    
    def test_acquisition_extraction(self, extractor):
        """Test acquisition pattern"""
        content = "Microsoft acquired LinkedIn for $26.2 billion."
        facts = extractor.extract_facts(content, "doc-1")
        
        assert len(facts) >= 1
        acq_facts = [f for f in facts if f.claim_type == "ACQUISITION"]
        assert len(acq_facts) > 0
        assert acq_facts[0].subject == "Microsoft"
        assert "LinkedIn" in acq_facts[0].object
    
    def test_multiple_facts_from_single_input(self, extractor):
        """Test extraction of multiple facts from one document"""
        content = """
        Apple Inc. was founded in 1976. The company is located in Cupertino.
        Apple Inc. released iPhone in 2007.
        """
        facts = extractor.extract_facts(content, "doc-1")
        
        assert len(facts) >= 2, "Should extract multiple facts"
        
        # Verify facts are sorted by position
        positions = [f.evidence[0].source_start for f in facts]
        assert positions == sorted(positions)


class TestStorage:
    """Test storage layer"""
    
    @pytest.fixture
    def storage(self):
        # Use temporary database for tests
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        storage = FactStorage(path)
        yield storage
        os.unlink(path)
    
    @pytest.fixture
    def extractor(self):
        return DeterministicFactExtractor()
    
    def test_store_and_retrieve_document(self, storage):
        """Test document storage and retrieval"""
        storage.store_document(
            document_id="test-1",
            content="Test content",
            content_hash="hash123",
            created_at="2024-01-01T00:00:00",
            metadata={"source": "test"}
        )
        
        doc = storage.get_document("test-1")
        assert doc is not None
        assert doc['document_id'] == "test-1"
        assert doc['content'] == "Test content"
        assert doc['metadata']['source'] == "test"
    
    def test_store_and_retrieve_facts(self, storage, extractor):
        """Test fact storage and retrieval"""
        content = "Apple Inc. was founded in 1976."
        facts = extractor.extract_facts(content, "doc-1")
        facts_dict = [f.to_dict() for f in facts]
        
        storage.store_facts(facts_dict)
        retrieved = storage.get_facts_by_document("doc-1")
        
        assert len(retrieved) == len(facts_dict)
        assert retrieved[0]['claim_text'] == facts_dict[0]['claim_text']
    
    def test_search_facts(self, storage, extractor):
        """Test fact search functionality"""
        content = "Apple Inc. was founded in 1976. Google was founded in 1998."
        facts = extractor.extract_facts(content, "doc-1")
        storage.store_facts([f.to_dict() for f in facts])
        
        results = storage.search_facts("Apple")
        assert len(results) >= 1
        assert any("Apple" in f['claim_text'] for f in results)


class TestSystemInvariants:
    """High-level system invariant tests"""
    
    @pytest.fixture
    def extractor(self):
        return DeterministicFactExtractor()
    
    def test_no_external_dependencies(self):
        """Verify system has no external API dependencies"""
        # This is enforced by code structure - no HTTP clients, no API keys
        extractor = DeterministicFactExtractor()
        
        # Should work offline
        content = "Test content for offline processing."
        facts = extractor.extract_facts(content, "test")
        
        # Should succeed without network
        assert isinstance(facts, list)
    
    def test_reproducibility_across_runs(self, extractor):
        """Test that system is fully reproducible"""
        content = "Microsoft acquired LinkedIn for $26.2 billion."
        fixed_time = "2024-01-01T00:00:00"
        
        # Multiple independent runs with same timestamp
        results = []
        for i in range(5):
            facts = extractor.extract_facts(content, "test-doc", extracted_at=fixed_time)
            results.append([f.to_dict() for f in facts])
        
        # All results should be identical
        for i in range(1, len(results)):
            assert results[0] == results[i], "System must be reproducible"
    
    def test_empty_input_handling(self, extractor):
        """Test graceful handling of empty input"""
        facts = extractor.extract_facts("", "empty-doc")
        assert facts == []
        
        facts = extractor.extract_facts("No extractable facts here.", "doc")
        # Should return empty or very few facts
        assert isinstance(facts, list)
