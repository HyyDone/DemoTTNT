"""Chỉ diễn đạt kết quả đã lọc. Không dùng đầu ra mô hình để tạo thẻ phòng."""
import json
import os
import re

import requests

from catalog import AREAS, AMENITIES


def advise(criteria, rooms):
    fallback = f"Mình tìm được {len(rooms)} phòng còn trống theo tiêu chí của bạn. Phòng {rooms[0]['code']} có giá thấp nhất."
    # Giữ giá và mã cụ thể ở thẻ SQL, chỉ gửi thông tin cần cho lời khuyên.
    info = dict(khu_vuc=AREAS[criteria['area']][0],ngan_sach=criteria['price'],
                tien_ich=[AMENITIES[k][0] for k in criteria.get('amenities',[])],
                tien_ich_phong_re_nhat=rooms[0]['labels'])
    messages = [
        {'role':'system','content':(
            'Bạn là trợ lý tìm phòng. Dùng tiếng Việt tự nhiên, tối đa 2 câu ngắn, không Markdown. '
            'Gợi ý dựa trên tiện ích hoặc khu vực trong dữ liệu đã lọc. Không tự thêm thông tin. '
            'Không nhắc đến giá, số lượng, mã phòng, diện tích hay bất kỳ con số nào. '
            'Phần mềm tự hiển thị số liệu và mã phòng. '
            'Chỉ trả về lời tư vấn.')},
        {'role':'user','content':json.dumps(info,ensure_ascii=False)+
            '\nNêu một lợi ích của tiện ích có sẵn trong phòng rẻ nhất. Không viết số hay giá.'}]
    try:
        url = os.getenv('OLLAMA_BASE_URL','http://localhost:11434').rstrip('/')
        model = os.getenv('OLLAMA_MODEL','qwen2.5:7b')
        response = requests.post(url+'/api/chat',json={'model':model,'messages':messages,'stream':False,
                                  'options':{'temperature':0,'num_predict':120}},
                                 timeout=(3,float(os.getenv('OLLAMA_TIMEOUT','35'))))
        response.raise_for_status()
        content = response.json()['message']['content']
        if (isinstance(content,str) and content.strip()
                and not re.search(r'\d|đồng|triệu|vnd|₫|m²',content,re.I)):
            return content.strip(),model
    except (requests.RequestException,ValueError,KeyError,TypeError):
        pass
    return fallback,'Mẫu dự phòng'
