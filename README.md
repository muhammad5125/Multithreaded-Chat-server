# Multi-threaded Chat Server with Moderation Tools

A real-time, multi-client chat application built with raw TCP sockets. The
server handles multiple concurrent clients using threads, with moderator
commands for managing the chat room.

## Features

- Multi-threaded server supporting concurrent client connections
- Moderator commands: `/mute`, `/kick`, `/broadcast`
- Role-based permission checks (only moderators can run commands)
- Thread-safe shared client state using locks
- Graceful client disconnect and server shutdown handling
- Simple command-line chat client

## Tech Stack

Python · Sockets · Multithreading

## How to Run

Start the server:
```bash
python server.py
```

Start one or more clients (in separate terminals):
```bash
python client.py
```

Connect as a moderator by entering the username `admin`.

## Files

- `server.py` — multi-threaded chat server with moderation logic
- `client.py` — command-line chat client
