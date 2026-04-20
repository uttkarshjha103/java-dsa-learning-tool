# Implementation Plan: C++ Console Chat Application

## Overview

Incremental implementation starting with the shared data structures (ChatHistory, message formatting, User_Map helpers), then the server core, then the client, and finally wiring everything together. Tests are placed close to the code they validate.

## Tasks

- [x] 1. Set up project structure and shared headers
  - Create `chat-application/` directory with `message.h`, `user.h`, `chat_history.h`, `chat_history.cpp`
  - Define `HistoryNode` struct and `ChatHistory` class interface in `chat_history.h`
  - Define `Message` and `User` structs in `message.h` and `user.h`
  - Include all required headers: `<winsock2.h>`, `<ws2tcpip.h>`, `<thread>`, `<mutex>`, `<queue>`, `<map>`, `<string>`, `<fstream>`
  - _Requirements: 1.1, 4.1, 9.4_

- [x] 2. Implement ChatHistory linked list
  - [x] 2.1 Implement `ChatHistory` class in `chat_history.cpp`
    - Implement constructor (head=nullptr, tail=nullptr, size=0)
    - Implement `append()` with O(1) tail pointer insertion
    - Implement destructor to free all nodes
    - Implement `getSize()` accessor
    - _Requirements: 4.1, 4.2_

  - [ ]* 2.2 Write property test for ChatHistory append size invariant
    - **Property 6: Chat History Append Size Invariant**
    - **Validates: Requirements 4.2**
    - For any N random strings appended, `getSize()` should equal N
    - Tag: `// Feature: cpp-chat-application, Property 6`

  - [x] 2.3 Implement `saveToFile()` and `loadFromFile()` in `chat_history.cpp`
    - `saveToFile`: traverse head→tail, write each message as a line to the file
    - `loadFromFile`: read line-by-line, call `append()` for each line
    - Handle file-not-found gracefully (no-op on load)
    - _Requirements: 4.3, 4.4, 4.5_

  - [ ]* 2.4 Write property test for ChatHistory round trip
    - **Property 1: Chat History Round Trip**
    - **Validates: Requirements 4.3, 4.4**
    - For any vector of random strings, save to temp file then load into new ChatHistory — messages match in order
    - Tag: `// Feature: cpp-chat-application, Property 1`

- [x] 3. Checkpoint — Ensure ChatHistory tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 4. Implement message formatting and User_Map helpers
  - [x] 4.1 Implement `formatMessage(username, text)` free function in a new `utils.h`
    - Returns `"[" + username + "]: " + text + "\n"`
    - Implement `sanitizeUsername(input)` — returns `"Anonymous"` if input is empty or all-whitespace
    - _Requirements: 2.4, 2.5, 5.4_

  - [ ]* 4.2 Write property test for message formatting invariant
    - **Property 5: Message Formatting Invariant**
    - **Validates: Requirements 2.4, 5.4**
    - For any username + message text, output matches pattern `\[.+\]: .+\n`
    - Tag: `// Feature: cpp-chat-application, Property 5`

  - [ ]* 4.3 Write property test for empty username fallback
    - **Property 7: Empty Username Fallback**
    - **Validates: Requirements 2.5**
    - For any empty or whitespace-only string, `sanitizeUsername()` returns `"Anonymous"`
    - Tag: `// Feature: cpp-chat-application, Property 7`

- [x] 5. Implement Message Queue with thread safety
  - [x] 5.1 Implement a thread-safe `MessageQueue` wrapper class in `message_queue.h`
    - Wraps `std::queue<std::string>` with `std::mutex` and `std::lock_guard`
    - Expose `push(msg)`, `tryPop(msg)` (returns bool), `empty()` methods
    - _Requirements: 3.1, 3.2, 3.3, 3.5_

  - [ ]* 5.2 Write property test for Message Queue FIFO ordering
    - **Property 2: Message Queue FIFO Ordering**
    - **Validates: Requirements 3.2, 3.3**
    - For any sequence of strings, push all then pop all — output order equals input order
    - Tag: `// Feature: cpp-chat-application, Property 2`

- [x] 6. Implement User Map with thread safety
  - [x] 6.1 Implement a thread-safe `UserMap` wrapper class in `user_map.h`
    - Wraps `std::map<SOCKET, std::string>` with `std::mutex` and `std::lock_guard`
    - Expose `insert(socket, username)`, `remove(socket)`, `getUsername(socket)`, `getAll()` methods
    - _Requirements: 2.1, 2.2, 2.3, 7.1_

  - [ ]* 6.2 Write property test for User Map insert-lookup consistency
    - **Property 3: User Map Insert-Lookup Consistency**
    - **Validates: Requirements 2.2, 2.4**
    - For any (int socket, string username) pair, insert then lookup returns same username
    - Tag: `// Feature: cpp-chat-application, Property 3`

  - [ ]* 6.3 Write property test for User Map remove consistency
    - **Property 4: User Map Remove Consistency**
    - **Validates: Requirements 2.3**
    - For any socket in the map, after `remove()`, `getUsername()` returns empty/not-found
    - Tag: `// Feature: cpp-chat-application, Property 4`

- [x] 7. Checkpoint — Ensure all data structure tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement the Server
  - [x] 8.1 Implement Winsock2 initialization and server socket setup in `server.cpp`
    - Call `WSAStartup`, create TCP socket, `setsockopt`, `bind` to port 8080, `listen`
    - On any failure print error with `WSAGetLastError()` and exit non-zero
    - _Requirements: 1.1, 1.5, 1.6_

  - [x] 8.2 Implement `acceptClients()` loop in `server.cpp`
    - Loop calling `accept()`, on success spawn `std::thread` running `handleClient(socket)`
    - Store thread in a `std::vector<std::thread>` for later join
    - _Requirements: 1.2, 1.3_

  - [x] 8.3 Implement `handleClient(SOCKET)` in `server.cpp`
    - First `recv` call reads the username; call `sanitizeUsername()`, insert into `UserMap`
    - Loop `recv()` for messages; on receive push formatted message to `MessageQueue`
    - On `recv` returning 0 or error, remove user from `UserMap`, `closesocket()`, log disconnect
    - Detect `/quit` command and handle clean disconnect
    - _Requirements: 1.4, 2.2, 2.3, 3.2, 6.7, 8.5_

  - [x] 8.4 Implement `broadcasterLoop()` in `server.cpp`
    - Spin loop calling `MessageQueue::tryPop()`; on success call `broadcastMessage()`
    - `broadcastMessage()` iterates `UserMap::getAll()`, calls `send()` on each socket
    - On `send()` failure remove that client from `UserMap` and `closesocket()`
    - Append broadcast message to `ChatHistory` (mutex-protected)
    - _Requirements: 3.3, 3.4, 5.1, 5.3, 4.2, 7.3_

  - [x] 8.5 Implement `saveAndShutdown()` and signal handling in `server.cpp`
    - Register `SIGINT` handler that sets a global `running = false` flag
    - On shutdown: call `ChatHistory::saveToFile("chat_history.txt")`, close all sockets, `WSACleanup()`
    - Load existing history from file on startup before accepting connections
    - _Requirements: 8.1, 8.2, 8.3, 4.4_

- [x] 9. Checkpoint — Build and smoke-test the server
  - Compile with `g++ -o server server.cpp chat_history.cpp -lws2_32 -std=c++17 -pthread`
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Implement the Client
  - [x] 10.1 Implement Winsock2 init and server connection in `client.cpp`
    - `WSAStartup`, create TCP socket, `connect` to `127.0.0.1:8080`
    - On failure print error and exit non-zero
    - _Requirements: 6.1, 6.6_

  - [x] 10.2 Implement username handshake and input loop in `client.cpp`
    - Prompt user for username, `send` to server
    - Spawn `std::thread` running `receiveLoop(socket)`
    - Main thread reads `std::getline`, sends message; on `/quit` break loop, disconnect
    - _Requirements: 6.2, 6.3, 6.4, 6.7_

  - [x] 10.3 Implement `receiveLoop(SOCKET)` in `client.cpp`
    - Block on `recv()`, print received message to console immediately
    - On `recv` returning 0 or error, print disconnect notice and return
    - _Requirements: 6.5, 6.6_

  - [x] 10.4 Implement clean client shutdown in `client.cpp`
    - On `/quit` or receive error: `closesocket()`, `WSACleanup()`, join receive thread
    - _Requirements: 8.4_

- [x] 11. Write README.md with build and run instructions
  - Document g++ build commands for server and client
  - Document MSVC build commands
  - Document how to run: start server first, then one or more clients
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 12. Final checkpoint — Full build and integration verification
  - Compile both server and client with g++ and verify no errors
  - Ensure all unit and property tests pass
  - Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Property tests use RapidCheck (header-only, works with MinGW and MSVC)
- Each property test runs minimum 100 iterations
- Checkpoints ensure incremental validation at each major milestone
