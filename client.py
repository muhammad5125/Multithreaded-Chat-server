import socket
import threading
import sys

HOST = '127.0.0.1'
PORT = 5555

shutdown_event = threading.Event()

def receive_messages(client_socket):
    while not shutdown_event.is_set():
        try:
            message = client_socket.recv(1024).decode('utf-8')
            if not message:
                print("\n[SYSTEM] Disconnected from server.")
                shutdown_event.set()
                break
            
            print(f"\r{message}\n> ", end="", flush=True)
            
        except (OSError, ConnectionAbortedError, ConnectionResetError):
            if not shutdown_event.is_set():
                print("\n[SYSTEM] Connection to server lost.")
                shutdown_event.set()
            break
        except Exception as e:
            if not shutdown_event.is_set():
                print(f"\n[SYSTEM ERROR] {e}")
            break

def start_client():
    try:
        username = input("Enter your username: ")
    except KeyboardInterrupt:
        sys.exit(0)

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((HOST, PORT))
    except Exception as e:
        print(f"Failed to connect to server: {e}")
        return

    client.send(username.encode('utf-8'))

    receive_thread = threading.Thread(target=receive_messages, args=(client,))
    receive_thread.daemon = True 
    receive_thread.start()

    print("Type your messages below. Press Enter to send. Type 'quit' to exit.")
    
    try:
        while not shutdown_event.is_set():
            message = input("> ")
            
            if shutdown_event.is_set():
                break

            if message.lower() == 'quit':
                shutdown_event.set()
                break
            
            if message.strip():
                try:
                    client.send(message.encode('utf-8'))
                except Exception:
                    print("\n[SYSTEM] Failed to send message.")
                    shutdown_event.set()
                    break
                    
    except KeyboardInterrupt:
        print("\n[SYSTEM] Closing connection...")
        shutdown_event.set()
    finally:
        try:
            client.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass # Socket might already be closed
        client.close()
        sys.exit(0)

if __name__ == "__main__":
    start_client()