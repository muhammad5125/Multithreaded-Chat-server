import socket
import threading
import sys

HOST = '127.0.0.1'
PORT = 5555

clients = {}
clients_lock = threading.Lock()
shutdown_event = threading.Event()

def broadcast(message, sender_socket=None, is_system=False):
  
    with clients_lock:
        target_clients = list(clients.keys())
    
    failed_clients = []
    
    for client in target_clients:
        if client != sender_socket or is_system:
            try:
                client.send(message.encode('utf-8'))
            except Exception:
                failed_clients.append(client)
                
    for client in failed_clients:
        remove_client(client)

def remove_client(client_socket):
    username = None
    
    with clients_lock:
        if client_socket in clients:
            username = clients[client_socket]['username']
            del clients[client_socket]
            
    if username:
        print(f"[LOG] {username} disconnected.")
        try:
            client_socket.close()
        except Exception:
            pass 
        
        broadcast(f"[SYSTEM] {username} has left the chat.", is_system=True)

def handle_client(client_socket):
    try:
        username = client_socket.recv(1024).decode('utf-8')
        if not username:
            return
            
        is_mod = (username.lower() == 'admin')
        
        with clients_lock:
            clients[client_socket] = {'username': username, 'muted': False, 'is_mod': is_mod}

        role = "Moderator" if is_mod else "Standard User"
        client_socket.send(f"[SYSTEM] Welcome {username}! You are connected as a {role}.".encode('utf-8'))
        print(f"[LOG] {username} connected as {role}.")
        
        broadcast(f"[SYSTEM] {username} has joined the chat!", sender_socket=client_socket)

        while not shutdown_event.is_set():
            message = client_socket.recv(1024).decode('utf-8')
            if not message:
                break

            with clients_lock:
                if client_socket not in clients:
                    break
                user_info = clients[client_socket].copy()

            if message.startswith('/'):
                if not user_info['is_mod']:
                    client_socket.send("[SYSTEM ERROR] You lack moderator privileges.".encode('utf-8'))
                    continue

                parts = message.split(' ', 2)
                command = parts[0].lower()

                if command == '/mute' and len(parts) >= 2:
                    target = parts[1]
                    found = False
                    with clients_lock:
                        for sock, info in clients.items():
                            if info['username'] == target:
                                info['muted'] = True
                                target_sock = sock
                                found = True
                                break
                                
                    if found:
                        try:
                            target_sock.send("\n[SYSTEM] You have been MUTED by a moderator.\n> ".encode('utf-8'))
                        except:
                            pass
                        client_socket.send(f"[SYSTEM SUCCESS] {target} is now muted.".encode('utf-8'))
                    else:
                        client_socket.send(f"[SYSTEM ERROR] User '{target}' not found.".encode('utf-8'))

                elif command == '/kick' and len(parts) >= 2:
                    target = parts[1]
                    target_sock = None
                    with clients_lock:
                        for sock, info in clients.items():
                            if info['username'] == target:
                                target_sock = sock
                                break
                    
                    if target_sock:
                        try:
                            target_sock.send("\n[SYSTEM] You have been KICKED from the server.\n".encode('utf-8'))
                        except:
                            pass
                        remove_client(target_sock)
                        broadcast(f"[SYSTEM] {target} was kicked by a moderator.", is_system=True)
                    else:
                        client_socket.send(f"[SYSTEM ERROR] User '{target}' not found.".encode('utf-8'))

                elif command == '/broadcast' and len(parts) >= 2:
                    announcement = message.split(' ', 1)[1]
                    broadcast(f"\n[BROADCAST ANNOUNCEMENT] {announcement}\n", is_system=True)
                
                else:
                    client_socket.send("[SYSTEM ERROR] Invalid command usage.".encode('utf-8'))

            else:
                if user_info['muted']:
                    client_socket.send("[SYSTEM] You are muted and cannot send messages.".encode('utf-8'))
                else:
                    formatted_message = f"{user_info['username']}: {message}"
                    print(f"[CHAT] {formatted_message}") 
                    broadcast(formatted_message, sender_socket=client_socket)

    except (ConnectionResetError, BrokenPipeError):
        # Client abruptly dropped connection
        pass
    except Exception as e:
        print(f"[ERROR] Exception in client handler: {e}")
    finally:
        remove_client(client_socket)

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    
    # Timeout prevents accept() from blocking KeyboardInterrupt
    server.settimeout(1.0) 
    print(f"[*] Master Server listening on {HOST}:{PORT}. Press Ctrl+C to stop.")

    try:
        while not shutdown_event.is_set():
            try:
                client_socket, address = server.accept()
                thread = threading.Thread(target=handle_client, args=(client_socket,))
                thread.daemon = True
                thread.start()
            except socket.timeout:
                continue
            except OSError:
                break
                
    except KeyboardInterrupt:
        print("\n[SYSTEM] Initiating graceful server shutdown...")
        shutdown_event.set()
        
    finally:
        # Proper Teardown Sequence
        broadcast("\n[SYSTEM] Server is shutting down. You are being disconnected.", is_system=True)
        
        with clients_lock:
            for client_socket in list(clients.keys()):
                try:
                    client_socket.close()
                except:
                    pass
            clients.clear()
            
        server.close()
        print("[*] Server completely shut down.")
        sys.exit(0)

if __name__ == "__main__":
    start_server()