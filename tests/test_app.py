from unittest.mock import Mock, patch

import pytest
import requests

import db
import experiment as exp
from app import create_app
from nlp.shared import budget, merge, tokenize
from nlp.models import ART, load_models


@pytest.fixture
def app(tmp_path):
    with patch('advisor.requests.post',side_effect=requests.ConnectionError):
        yield create_app(tmp_path/'rooms.db')


@pytest.fixture
def client(app):
    return app.test_client()


def chat(client,text,model='CRF'):
    response = client.post('/api/chat',json=dict(text=text,model=model))
    assert response.status_code==200, response.data
    return response.json


def codes(turn):
    return [r['code'] for r in turn['rooms']]


@pytest.mark.parametrize('model',['CRF','HMM'])
def test_demo_flow(client,app,model):
    a = chat(client,'Tìm phòng ở Bình Thạnh dưới 4 triệu, có máy lạnh.',model)
    assert codes(a)==['BT02'] and a['source']=='Mẫu dự phòng'
    b = chat(client,'Tăng lên tối đa 4,5 triệu',model)
    assert b['criteria']==dict(area='BT',price=dict(max=4500000,exclusive=False),amenities=['AC'])
    assert codes(b)==['BT02','BT03','BT04']
    c = chat(client,'Chuyển sang Gò Vấp',model)
    assert c['criteria']=={**b['criteria'],'area':'GV'}
    assert codes(c)==['GV02','GV03']
    assert len(client.get('/api/session').json['turns'])==3
    assert app.test_client().get('/api/session').json['criteria']=={}
    client.post('/api/reset',json={})
    assert client.get('/api/session').json['turns']==[]


@pytest.mark.parametrize('model',['CRF','HMM'])
def test_missing_and_boundaries(client,model):
    assert 'Ngân sách' in chat(client,'Tìm phòng ở Bình Thạnh',model)['reply']
    assert codes(chat(client,'dưới 4 triệu',model))==['BT01','BT02','BT06']
    assert codes(chat(client,'tối đa 4 triệu',model))==['BT01','BT02','BT06','BT03']
    client.post('/api/reset',json={})
    assert 'khu vực' in chat(client,'4tr',model)['reply']


def test_empty_and_relax(client):
    a = chat(client,'Tìm phòng ở Bình Thạnh dưới 4 triệu, có máy lạnh và ban công.')
    assert not codes(a) and 'muốn' in a['reply']
    assert a['criteria']['amenities']==['AC','BAL']
    assert chat(client,'Có')['criteria']==a['criteria']
    assert codes(chat(client,'Bỏ yêu cầu ban công'))==['BT02']
    assert codes(chat(client,'Bỏ tất cả tiện ích'))==['BT01','BT02','BT06']


def test_price_and_offsets():
    for phrase in ['4tr','4.000.000','4 triệu','tối đa 4 triệu']:
        assert budget(phrase)==dict(max=4000000,exclusive=False)
    assert budget('từ 3,5 đến 4 triệu')==dict(min=3500000,max=4000000)
    text = '  dưới 4tr!'
    ts = tokenize(text)
    assert merge(text,ts,['B-PRICE','I-PRICE','I-PRICE','O'])==[
        dict(type='PRICE',start=2,end=10,text='dưới 4tr')]


@pytest.mark.parametrize('failure',[requests.Timeout(),requests.HTTPError(response=Mock(status_code=404)),
                                    ValueError(),KeyError('message')])
def test_ollama_failure(client,failure):
    response = Mock()
    response.raise_for_status.side_effect = failure
    with patch('advisor.requests.post',return_value=response):
        turn = chat(client,'Bình Thạnh tối đa 4 triệu')
        assert len(codes(turn))==4 and turn['source']=='Mẫu dự phòng' and turn['reply']


def test_ollama_contract(client,monkeypatch):
    monkeypatch.setenv('OLLAMA_BASE_URL','http://localhost:11434/')
    monkeypatch.setenv('OLLAMA_MODEL','qwen2.5:7b')
    response = Mock()
    response.json.return_value = {'message':{'content':'Gợi ý thử nghiệm.'}}
    with patch('advisor.requests.post',return_value=response) as post:
        turn = chat(client,'Bình Thạnh dưới 4 triệu có máy lạnh')
        assert turn['reply']=='Gợi ý thử nghiệm.' and codes(turn)==['BT02']
        assert post.call_args.args==('http://localhost:11434/api/chat',)
        body = post.call_args.kwargs['json']
        assert body['stream'] is False and body['model']=='qwen2.5:7b'
        assert 'Máy lạnh' in str(body['messages']) and 'Ban công' not in str(body['messages'])


def test_invented_price(client):
    response = Mock()
    response.json.return_value = {'message':{'content':'Giá BT02 là 380,000 VND/tháng.'}}
    with patch('advisor.requests.post',return_value=response):
        turn = chat(client,'Bình Thạnh dưới 4 triệu có máy lạnh')
        assert turn['source']=='Mẫu dự phòng' and '380,000' not in turn['reply']
        assert turn['rooms'][0]['price']==3800000


def test_admin(client):
    room = dict(code='DEMO',area='BT',size=22.5,price=2800000,amenities=['AC'],available=True)
    assert client.post('/api/rooms',json=room).status_code==201
    assert client.post('/api/rooms',json=room).status_code==409
    assert client.post('/api/rooms',json={**room,'price':-1}).status_code==400
    assert client.post('/api/rooms',json={**room,'amenities':['X']}).status_code==400
    assert codes(chat(client,'Bình Thạnh dưới 3 triệu'))==['DEMO']
    assert client.put('/api/rooms/DEMO',json={**room,'available':False,'amenities':[]}).status_code==200
    assert codes(chat(client,'Bình Thạnh dưới 3 triệu'))==[]
    rooms = client.get('/api/rooms').json
    assert len(rooms)==27 and not next(r for r in rooms if r['code']=='DEMO')['amenities']


def test_pages_and_comparison(client,tmp_path,monkeypatch):
    for path in ['/','/rooms','/compare']:
        assert client.get(path).status_code==200
    assert client.post('/api/chat',json={'text':' '}).status_code==400
    data = client.post('/api/compare',json={'text':'Go Vap 4tr co may lanh'}).json
    for model in ['CRF','HMM']:
        assert data[model]['criteria']['area']=='GV'
        assert data[model]['criteria']['amenities']==['AC']
    monkeypatch.setattr('app.ART',tmp_path)
    assert client.get('/api/report').json is None


def test_corpus_and_fixed_rooms(tmp_path):
    data = exp.corpus()
    parts = exp.split(data)
    assert parts==exp.read(ART/'split.json')['groups']
    assert sum(map(len,parts.values()))==len(set(x['group'] for x in data))
    path = tmp_path/'fixed.db'
    db.init_demo(path)
    with db.database(path) as sql:
        exp.verify_fixture(sql)
        for model in load_models().values():
            result = exp.room_score(model,sql)
            assert result['accuracy']==1, [x for x in result['cases'] if not x['ok']]
        sql('UPDATE rooms SET price=%s WHERE code=%s',(1,'BT01'))
    db.init_demo(path)
    with db.database(path) as sql, pytest.raises(ValueError):
        exp.verify_fixture(sql)
