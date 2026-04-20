# Design Document: C++ Console Chat Application

## Overview

A real-time multi-client console chat application built in C++ for Windows using Winsock2. A central server accepts multiple client connections, each handled in its own thread. Incoming messages are buffered in a FIFO queue, broadcast to all clients, and stored in a custom linked list that is persisted to disk on shutdown. The design demonstrates three core DSA concepts: `std::queue` (message processing), `std::map` (user management), and a custom singly linked list (chat history).

---

## Architecture

```mermaid
graph TD
    C1[Client 1] -- TCP/Winsock2 --> S[Server]
    C2[Client 2] -- TCP/Winsock2 --> S
    C3[Client N] -- TCP/Winsock2 --> S

    subgraph Server Process
        S --> AT[Accept Thread]
        AT --> T1[Client Thread 1]
        AT --> T2[Client Thread 2]
        T1 --> MQ[(Message Queue\nstd::queue)]
        T2 --> MQ
        MQ --> BT[Broadcaster Thread]
        BT --> UM[(User Map\nstd::map)]
        BT --> CH[(Chat History\nLinked List)]
        CH --> FILE[chat_history.txt]
    end
```

The server runs three categories of threads:
1. **Main/Accept Thread** — listens for new TCP connections and spawns client threads
2. **Client Handler Threads** — one per connected client; reads messages and enqueues them
3. **Broadcaster Thread** — dequeues messages, looks up usernames, broadcasts to all sockets, appends to history

---

## Components and Interfaces

### message.h — Message Structure

```cpp
#pragma once
#include <string>

struct Message {
    std::string content;   // Formatted: "[Username]: text"
    std::string sender;    // Raw username
};
```

### user.h — User Data

```cpp
#pragma once
#include <string>
#include <winsock2.h>

struct User {
    SOCKET socket;
    std::string username;
};
```

### ChatHistory (chat_history.cpp / chat_history.h)

Custom singly linked list. Provides O(1) append via a tail pointer.

```cpp
struct HistoryNode {
    std::string message;
    HistoryNode* next;
};

class ChatHistory {
public:
    ChatHistory();
    ~ChatHistory();
    void append(const std::string& msg);       // O(1) - uses tail pointer
    void loadFromFile(const std::string& path);
    void saveToFile(const std::string& path) const;
private:
    HistoryNode* head;
    HistoryNode* tail;
    int size;
};
```

### Server (server.cpp)

| Responsibility | Data Structure | Thread Safety |
|---|---|---|
| User registry | `std::map<SOCKET, std::string>` | `std::mutex userMapMutex` |
| Message buffering | `std::queue<std::string>` | `std::mutex queueMutex` |
| Chat history | `ChatHistory` (linked list) | `std::mutex historyMutex` |
| Broadcasting | iterates User_Map | protected by `userMapMutex` |

Key functions:
```cpp
void acceptClients(SOCKET serverSocket);
void handleClient(SOCKET clientSocket);
void broadcasterLoop();
void broadcastMessage(const std::string& msg, SOCKET sender);
void saveAndShutdown();
```

### Client (client.cpp)

Two threads:
- **Main thread** — reads user input and sends to server
- **Receive thread** — blocks on `recv()` and prints incoming messages

```cpp
void receiveLoop(SOCKET sock);
int main();  // connect, username handshake, spawn receiveLoop thread, input loop
```

---

## Data Models

### User Map

```
std::map<SOCKET, std::string>
  Key:   SOCKET (integer file descriptor)
  Value: username string

Operations:
  Insert  O(log n) — on client connect
  Lookup  O(log n) — on message format
  Delete  O(log n) — on client disconnect
  Iterate O(n)     — on broadcast
```

### Message Queue

```
std::queue<std::string>
  Enqueue: client handler thread pushes formatted message
  Dequeue: broadcaster thread pops and sends

FIFO guarantee ensures message ordering is preserved across all clients.
```

### Chat History Linked List

```
HistoryNode { string message; HistoryNode* next; }

head --> [msg1] --> [msg2] --> ... --> [msgN] --> nullptr
                                         ^
                                        tail (O(1) append)

Load: read file line-by-line, append each line
Save: traverse head to tail, write each node to file
```

### Message Format

All messages transmitted over the wire and stored in history use the format:

```
[Username]: Message text\n
```

Special client commands:
- `/quit` — client disconnects cleanly

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Property 1: Chat History Round Trip
*For any* sequence of messages appended to a ChatHistory instance, saving to a file and then loading from that file into a new ChatHistory instance should produce a list with identical messages in the same order.
**Validates: Requirements 4.3, 4.4**

Property 2: Message Queue FIFO Ordering
*For any* sequence of messages enqueued into the Message_Queue, dequeuing all messages should produce them in the exact same order they were enqueued.
**Validates: Requirements 3.2, 3.3**

Property 3: User Map Insert-Lookup Consistency
*For any* socket descriptor and username pair inserted into the User_Map, a subsequent lookup by that socket descriptor should return the same username.
**Validates: Requirements 2.2, 2.4**

Property 4: User Map Remove Consistency
*For any* socket descriptor present in the User_Map, after removal, a lookup for that socket descriptor should return "not found" (end iterator).
**Validates: Requirements 2.3**

Property 5: Message Formatting Invariant
*For any* username and message text, the formatted output should always match the pattern `[Username]: Message\n` — the username is always enclosed in brackets and followed by a colon and space.
**Validates: Requirements 2.4, 5.4**

Property 6: Chat History Append Size Invariant
*For any* ChatHistory instance, appending N messages should result in the list containing exactly N more nodes than before.
**Validates: Requirements 4.2**

Property 7: Empty Username Fallback
*For any* client that sends an empty string as a username, the Server should store `"Anonymous"` in the User_Map for that socket.
**Validates: Requirements 2.5**

---

## Error Handling

| Scenario | Handling |
|---|---|
| `WSAStartup` fails | Print error + `WSAGetLastError()`, exit non-zero |
| `bind()` fails | Print error + port number, exit non-zero |
| `accept()` fails | Log error, continue accept loop |
| `recv()` returns 0 or error | Client disconnected; remove from User_Map, close socket |
| `send()` fails during broadcast | Remove client from User_Map, close socket, log warning |
| Chat history file unwritable | Print warning, continue without persistence |
| Empty username from client | Assign `"Anonymous"` as default |
| Client sends `/quit` | Server detects, removes user, closes socket cleanly |

All mutex acquisitions use `std::lock_guard<std::mutex>` to guarantee release on all code paths including exceptions.

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are used together for comprehensive coverage.

**Unit tests** cover:
- Specific message formatting examples (`[Alice]: Hello`)
- Edge cases: empty username → `"Anonymous"`, empty message body
- ChatHistory load/save with a known fixture file
- User_Map insert, lookup, and remove with concrete socket values
- Client `/quit` command parsing

**Property-based tests** cover universal properties across randomly generated inputs. The recommended library is **RapidCheck** (C++ property-based testing library, header-only, works with MinGW and MSVC).

### Property-Based Test Configuration

Each property test must run a minimum of 100 iterations. Each test is tagged with a comment in the format:

```
// Feature: cpp-chat-application, Property N: <property_text>
```

| Property | Test Description |
|---|---|
| Property 1 | For any list of random strings, save ChatHistory to temp file then reload — messages match in order |
| Property 2 | For any sequence of strings, enqueue all then dequeue all — output order equals input order |
| Property 3 | For any (socket, username) pair, insert into map then lookup — returns same username |
| Property 4 | For any socket in map, remove then lookup — returns map::end |
| Property 5 | For any username + message, formatMessage() output matches regex `\[.+\]: .+` |
| Property 6 | For any N random messages appended, history size increases by exactly N |
| Property 7 | For any empty or whitespace-only username input, stored username equals `"Anonymous"` |

### Build and Test Commands

```bash
# Build server (MinGW)
g++ -o server server.cpp chat_history.cpp -lws2_32 -std=c++17 -pthread

# Build client (MinGW)
g++ -o client client.cpp -lws2_32 -std=c++17 -pthread

# Build tests (MinGW, with RapidCheck)
g++ -o tests tests/test_main.cpp chat_history.cpp -lws2_32 -std=c++17 -I./rapidcheck/include -L./rapidcheck/build -lrapidcheck

# MSVC
cl /std:c++17 server.cpp chat_history.cpp /link ws2_32.lib
cl /std:c++17 client.cpp /link ws2_32.lib
```
