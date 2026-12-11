import json
import pytest
from src.assurance.guardrails import sensitive
from src.assurance.validators import validate
from src.ingestion.indexer import chunks

class Tokenizer:
    def encode(self, text, add_special_tokens=False): return list(range(int(text)))
    def decode(self, ids, skip_special_tokens=True): return ','.join(map(str,ids))

def test_chunk_overlap():
    parts=list(chunks('11',Tokenizer(),size=5,overlap=2))
    assert parts==['0,1,2,3,4','3,4,5,6,7','6,7,8,9,10']

def test_sensitive_patterns():
    assert sensitive('synthetic person@example.com')
    assert sensitive('synthetic 123-45-6789')
    assert not sensitive('How should I evaluate bias?')

def test_citation_validation():
    payload={'status':'answered','answer':'Answer','framework_functions':['GOVERN'],'claims':[{'statement':'Claim','source_ids':['valid']}],'recommendations':[],'limitations':[]}
    assert validate(json.dumps(payload),'governance',[{'id':'valid'}]).status=='answered'
    with pytest.raises(ValueError): validate(json.dumps(payload),'governance',[{'id':'other'}])

def test_invalid_output():
    with pytest.raises(ValueError): validate('not json','governance',[])
