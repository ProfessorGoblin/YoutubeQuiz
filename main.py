from app import app

if __name__ == '__main__':
    # Production-ready configuration
    import os
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=5000, debug=debug_mode, threaded=True)
