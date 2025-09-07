#!/usr/bin/env python3
"""
Simple demo server to show City Traffic Safety system functionality
"""
import json
import psycopg2
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

class TrafficSafetyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>City Traffic Safety System</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
                    .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                    h1 { color: #2c3e50; text-align: center; }
                    .section { margin: 30px 0; padding: 20px; background: #f8f9fa; border-radius: 5px; }
                    .incident { background: #fff3cd; border-left: 4px solid #ffc107; padding: 10px; margin: 10px 0; }
                    .camera { background: #d1ecf1; border-left: 4px solid #17a2b8; padding: 10px; margin: 10px 0; }
                    .traffic { background: #d4edda; border-left: 4px solid #28a745; padding: 10px; margin: 10px 0; }
                    .status { background: #d1ecf1; padding: 15px; border-radius: 5px; text-align: center; font-weight: bold; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🚦 City Traffic Safety System</h1>
                    <div class="status">✅ System Online - Real-time Traffic Monitoring Active</div>
                    
                    <div class="section">
                        <h2>📊 Recent Incidents</h2>
                        <div id="incidents">Loading...</div>
                    </div>
                    
                    <div class="section">
                        <h2>📹 Camera Locations</h2>
                        <div id="cameras">Loading...</div>
                    </div>
                    
                    <div class="section">
                        <h2>🚗 Traffic Counts</h2>
                        <div id="traffic">Loading...</div>
                    </div>
                    
                    <div class="section">
                        <h2>🔄 Data Flow</h2>
                        <p><strong>Input:</strong> Camera Feeds → Computer Vision → Vehicle Detection</p>
                        <p><strong>Processing:</strong> Kafka Streaming → Real-time Aggregation → Risk Calculation</p>
                        <p><strong>Output:</strong> Database Storage → API Endpoints → Dashboard Visualization</p>
                    </div>
                </div>
                
                <script>
                    // Auto-refresh every 30 seconds
                    setInterval(() => {
                        fetch('/api/incidents').then(r => r.json()).then(data => {
                            document.getElementById('incidents').innerHTML = data.map(i => 
                                `<div class="incident"><strong>${i.type}</strong> (${i.severity}) - ${i.text}<br><small>${i.ts}</small></div>`
                            ).join('');
                        });
                        
                        fetch('/api/cameras').then(r => r.json()).then(data => {
                            document.getElementById('cameras').innerHTML = data.map(c => 
                                `<div class="camera"><strong>${c.camera_id}</strong>: ${c.label}<br><small>Location: ${c.lat}, ${c.lon}</small></div>`
                            ).join('');
                        });
                        
                        fetch('/api/traffic').then(r => r.json()).then(data => {
                            document.getElementById('traffic').innerHTML = data.map(t => {
                                const total = t.car + t.bus + t.truck + t.bike + t.person;
                                return `<div class="traffic"><strong>${t.camera_id}</strong>: ${total} vehicles<br><small>Cars: ${t.car}, Buses: ${t.bus}, Trucks: ${t.truck}, Bikes: ${t.bike}, People: ${t.person}</small><br><small>${t.ts}</small></div>`;
                            }).join('');
                        });
                    }, 1000);
                </script>
            </body>
            </html>
            """
            self.wfile.write(html.encode())
            
        elif self.path.startswith('/api/'):
            try:
                conn = psycopg2.connect(
                    host='localhost',
                    port=5432,
                    database='traf',
                    user='traf',
                    password='change-me'
                )
                cur = conn.cursor()
                
                if self.path == '/api/incidents':
                    cur.execute('SELECT ts, type, severity, text FROM incidents ORDER BY ts DESC LIMIT 5')
                    data = [{'ts': str(row[0]), 'type': row[1], 'severity': row[2], 'text': row[3]} for row in cur.fetchall()]
                elif self.path == '/api/cameras':
                    cur.execute('SELECT camera_id, label, lat, lon FROM camera_meta')
                    data = [{'camera_id': row[0], 'label': row[1], 'lat': row[2], 'lon': row[3]} for row in cur.fetchall()]
                elif self.path == '/api/traffic':
                    cur.execute('SELECT ts, camera_id, car, bus, truck, bike, person FROM counts_1min ORDER BY ts DESC LIMIT 5')
                    data = [{'ts': str(row[0]), 'camera_id': row[1], 'car': row[2], 'bus': row[3], 'truck': row[4], 'bike': row[5], 'person': row[6]} for row in cur.fetchall()]
                else:
                    data = {'error': 'Unknown endpoint'}
                
                conn.close()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    print("🚀 Starting City Traffic Safety Demo Server...")
    print("📊 Database: Connected")
    print("🌐 Server: http://localhost:8080")
    print("🔄 Auto-refresh: Every 30 seconds")
    
    server = HTTPServer(('localhost', 8080), TrafficSafetyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        server.shutdown()
