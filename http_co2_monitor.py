#!/usr/bin/env python3
import argparse
import serial
import time
import webbrowser
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import json
import os


class CO2Handler(BaseHTTPRequestHandler):
    """HTTP request handler for CO2 readings and HTML frontend."""
    
    def do_GET(self):
        """Handle GET requests."""
        if self.path == "/read":
            self.handle_co2_read()
        else:
            self.handle_html()
    
    def handle_co2_read(self):
        """Read CO2 value from serial port and return as JSON."""
        print(f"{time.strftime('%H:%M:%S')} - Reading CO2 value...")
        
        try:
            self.server.serial.reset_input_buffer()
            self.server.serial.write(self.server.cmd)
            time.sleep(0.120)
            
            json_response = '{"error":"timeout"}'
            
            if self.server.serial.in_waiting >= 9:
                buf = self.server.serial.read(9)
                if buf[0] == 0xFF and buf[1] == 0x86:
                    co2 = (buf[2] * 256) + buf[3]
                    json_response = json.dumps({"co2": co2})
            
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json_response.encode("utf-8"))
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
    
    def handle_html(self):
        """Serve the HTML frontend."""
        try:
            html_path = os.path.join(
                os.path.dirname(__file__),
                "co2-monitor.html"
            )
            with open(html_path, "r", encoding="utf-8") as f:
                html = f.read()
            
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        except FileNotFoundError:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"HTML file not found")
    
    def log_message(self, format, *args):
        """Suppress default logging."""
        return


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="CO2 Monitor HTTP Server")
    parser.add_argument("--com-port", default="COM3", help="Serial port (default: COM3)")
    parser.add_argument("--http-port", type=int, default=8080, help="HTTP port (default: 8080)")
    args = parser.parse_args()
    
    try:
        # Initialize serial connection
        serial_conn = serial.Serial(args.com_port, 9600, timeout=1)
        cmd = bytes([0xFF, 0x01, 0x86, 0x00, 0x00, 0x00, 0x00, 0x00, 0x79])
        
        # Start HTTP server
        server = HTTPServer(("localhost", args.http_port), CO2Handler)
        server.serial = serial_conn
        server.cmd = cmd
        
        url = f"http://localhost:{args.http_port}/"
        print(f"CO2 Server running at {url} on {args.com_port}")
        print("Press Ctrl+C to stop.")
        
        # Open browser in background thread
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        
        # Run server
        server.serve_forever()
    
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'serial_conn' in locals() and serial_conn.is_open:
            serial_conn.close()
        if 'server' in locals():
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
