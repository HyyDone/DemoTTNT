import argparse
import json
import math
import os
import re
import secrets
import sqlite3
from collections import OrderedDict, deque
from threading import Lock

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

import db
from advisor import advise
from catalog import AREAS, AMENITIES
from nlp.models import ART, load_models
from nlp.shared import extract, revise

load_dotenv(db.ROOT/'.env')


def validate_room(data, code):
    if not isinstance(data,dict):
        raise ValueError('Dữ liệu phòng không hợp lệ.')
    item = {k:data.get(k) for k in ['code','area','price','size','available','amenities']}
    if code is not None:
        item['code'] = code
    if not isinstance(item['code'],str) or not re.fullmatch(r'[A-Z0-9_-]{1,16}',item['code']):
        raise ValueError('Mã phòng cần 1–16 ký tự A–Z, số, gạch ngang hoặc gạch dưới.')
    if not isinstance(item['area'],str) or item['area'] not in AREAS:
        raise ValueError('Hãy chọn khu vực trong danh sách.')
    if type(item['price']) is not int or not 0<item['price']<=2_000_000_000:
        raise ValueError('Nhập giá thuê là số nguyên dương tối đa 2 tỷ đồng.')
    size = item['size']
    if type(size) not in [int,float] or not 0<size<=99999.9 or round(size,1)!=size:
        raise ValueError('Nhập diện tích dương, tối đa một chữ số thập phân.')
    keys = item['amenities']
    if (type(item['available']) is not bool or not isinstance(keys,list)
        or not all(isinstance(k,str) and k in AMENITIES for k in keys) or len(set(keys))!=len(keys)):
        raise ValueError('Tiện ích hoặc tình trạng phòng không hợp lệ.')
    return item


def create_app(demo=None):
    app = Flask(__name__)
    key = os.getenv('FLASK_SECRET_KEY')
    app.secret_key = key if key and key!='replace_with_random_secret' else secrets.token_hex(32)
    app.config.update(MAX_CONTENT_LENGTH=16384,SESSION_COOKIE_SAMESITE='Strict')
    if demo:
        db.init_demo(demo)
    models = load_models()
    # Lịch sử có thể chứa nhiều thẻ phòng, chỉ lưu ID trong cookie.
    histories = OrderedDict()
    lock = Lock()

    def chat_state():
        with lock:
            if session.get('sid') not in histories:
                session['sid'] = secrets.token_hex(24)
                histories[session['sid']] = dict(criteria={},turns=deque(maxlen=100),model='CRF')
                if len(histories)>128:
                    histories.popitem(last=False)
            histories.move_to_end(session['sid'])
            return histories[session['sid']]

    @app.errorhandler(mysql.connector.IntegrityError)
    @app.errorhandler(sqlite3.IntegrityError)
    def duplicate(_):
        return jsonify(error='Mã phòng đã tồn tại hoặc danh mục không hợp lệ.'),409

    @app.errorhandler(mysql.connector.Error)
    @app.errorhandler(sqlite3.Error)
    def db_error(_):
        return jsonify(error='Không truy cập được dữ liệu phòng. Kiểm tra kết nối và các tệp SQL trong README.'),503

    @app.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(error=str(exc)),400

    @app.before_request
    def json_only():
        if request.method in ('POST','PUT') and not request.is_json:
            return jsonify(error='Cần gửi dữ liệu JSON.'),415

    @app.get('/')
    @app.get('/rooms')
    @app.get('/compare')
    def page():
        return render_template('index.html',page=request.path, demo=bool(demo),
                               areas={k:v[0] for k,v in AREAS.items()},
                               amenities={k:v[0] for k,v in AMENITIES.items()})

    @app.get('/api/session')
    def history():
        state = chat_state()
        return jsonify(criteria=state['criteria'],turns=list(state['turns']),model=state['model'])

    @app.post('/api/reset')
    def reset():
        with lock:
            histories.pop(session.pop('sid',None),None)
        chat_state()
        return jsonify(ok=True)

    def message():
        data = request.get_json()
        text = data.get('text') if isinstance(data,dict) else None
        if not isinstance(text,str) or not 0<len(text.strip())<=500:
            raise ValueError('Hãy nhập từ 1 đến 500 ký tự.')
        return text.strip()

    @app.post('/api/chat')
    def chat():
        text = message()
        state = chat_state()
        name = request.json.get('model',state['model'])
        if not isinstance(name,str) or name not in models:
            raise ValueError('Chọn CRF hoặc HMM.')
        parsed = extract(models[name],text)
        c = revise(state['criteria'],parsed['criteria'],text)
        rooms, source = [], None
        if 'area' not in c and 'price' not in c:
            reply = 'Bạn muốn ở khu vực nào và ngân sách mỗi tháng khoảng bao nhiêu?'
        elif 'area' not in c:
            reply = 'Bạn muốn tìm phòng ở khu vực nào?'
        elif 'price' not in c:
            reply = 'Ngân sách thuê phòng mỗi tháng của bạn là bao nhiêu?'
        else:
            with db.database(demo) as sql:
                rooms = db.search(sql,c)
            if rooms:
                reply, source = advise(c,rooms)
            else:
                suggestion = 'bỏ bớt tiện ích hoặc tăng ngân sách' if c['amenities'] else 'tăng ngân sách hoặc đổi khu vực'
                reply = f'Chưa có phòng trống phù hợp. Bạn có muốn {suggestion} không? Hãy cho mình biết tiêu chí muốn đổi nhé.'
        turn = dict(text=text,model=name,reply=reply,rooms=rooms,source=source,criteria=c,spans=parsed['spans'])
        state.update(criteria=c,model=name)
        state['turns'].append(turn)
        return jsonify(turn)

    @app.get('/api/rooms')
    def rooms():
        with db.database(demo) as sql:
            return jsonify(db.search(sql))

    @app.post('/api/rooms')
    @app.put('/api/rooms/<code>')
    def save(code=None):
        room = validate_room(request.get_json(), code)
        with db.database(demo) as sql:
            db.save(sql,room,code is not None)
        return jsonify(ok=True),200 if code else 201

    @app.post('/api/compare')
    def compare():
        text = message()
        return jsonify({name:extract(model,text) for name,model in models.items()})

    @app.get('/api/report')
    def report():
        path = ART/'report.json'
        if path.exists() and (ART/'split.json').exists():
            report = json.loads(path.read_text(encoding='utf8'))
            if report['split']==json.loads((ART/'split.json').read_text(encoding='utf8')):
                return jsonify(report)
        return jsonify(None)

    return app


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--port',type=int,default=5000)
    args = parser.parse_args()
    create_app(db.ROOT/'instance/demo.sqlite' if args.demo else None).run(host='127.0.0.1',port=args.port)
