import base64
import os

import cv2
import numpy as np
from flasgger import Swagger
from flask import Flask, jsonify, request
from flask_cors import CORS

from redness_service import detect_redness

app = Flask(__name__)
CORS(app)

swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec_1",
            "route": "/apispec_1.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/",
}
swagger = Swagger(app, config=swagger_config)


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy", "service": "redness-detection"})


@app.route('/test', methods=['GET'])
def test():
    return jsonify({"status": "API is running!"})


@app.route('/detect/redness', methods=['POST'])
def detect_redness_endpoint():
    """
    Kırmızı alan (redness) tespiti yapan endpoint.
    ---
    consumes:
      - multipart/form-data
    parameters:
      - name: image
        in: formData
        type: file
        required: true
        description: Tespit edilecek görüntü dosyası
    responses:
      200:
        description: Tespit tamamlandı (kızarıklık var ya da yok)
        schema:
          type: object
          properties:
            success:
              type: boolean
            redness_level:
              type: string
              description: "none / mild / moderate / severe"
            health_percentage:
              type: number
              description: "0-100 arası sağlık skoru. 100 = kızarıklık yok."
            image:
              type: string
              description: Base64 kodlu sonuç görüntüsü
      400:
        description: İstek hatası (görüntü yok veya decode edilemiyor)
      500:
        description: Sunucu hatası
    """
    try:
        if 'image' not in request.files:
            return jsonify({'success': False, 'error': 'No image file provided'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Invalid filename'}), 400

        image_bytes = file.read()
        nparr       = np.frombuffer(image_bytes, np.uint8)
        img         = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return jsonify({'success': False, 'error': 'Could not decode image'}), 400

        final_image, redness_level, health_percentage = detect_redness(img)

        _, buffer  = cv2.imencode('.png', final_image)
        img_base64 = base64.b64encode(buffer).decode('utf-8')

        return jsonify({
            'success':           True,
            'redness_level':     redness_level,
            'health_percentage': health_percentage,
            'image':             img_base64,
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    port  = int(os.environ.get('PORT', 5002))
    debug = os.environ.get('DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)