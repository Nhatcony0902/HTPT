"""Web GUI server for P2P Chat using standard library http.server."""
from __future__ import annotations
import base64
import json
import os
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from peer.node import PeerNode

HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>P2P Nexus Chat</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-gradient: linear-gradient(135deg, #0f0c1b 0%, #15102a 50%, #06020f 100%);
            --panel-bg: rgba(20, 15, 38, 0.6);
            --panel-border: rgba(255, 255, 255, 0.08);
            --accent-primary: #8a2be2;
            --accent-secondary: #00f2fe;
            --text-primary: #f5f4f9;
            --text-secondary: #a29db8;
            --active-glow: 0 0 15px rgba(0, 242, 254, 0.4);
            --shadow-glass: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Outfit', sans-serif;
            scrollbar-width: thin;
            scrollbar-color: var(--accent-primary) rgba(0, 0, 0, 0.2);
        }

        *::-webkit-scrollbar {
            width: 6px;
        }
        *::-webkit-scrollbar-track {
            background: rgba(0, 0, 0, 0.1);
        }
        *::-webkit-scrollbar-thumb {
            background-color: var(--accent-primary);
            border-radius: 20px;
        }

        body {
            background: var(--bg-gradient);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
            overflow: hidden;
        }

        .app-container {
            width: 100%;
            max-width: 1200px;
            height: 90vh;
            background: var(--panel-bg);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px border var(--panel-border);
            border-radius: 24px;
            box-shadow: var(--shadow-glass);
            display: grid;
            grid-template-columns: 320px 1fr;
            overflow: hidden;
            border: 1px solid var(--panel-border);
        }

        /* Sidebar style */
        .sidebar {
            background: rgba(10, 7, 20, 0.5);
            border-right: 1px solid var(--panel-border);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }

        .user-profile {
            padding: 24px;
            border-bottom: 1px solid var(--panel-border);
            display: flex;
            align-items: center;
            gap: 16px;
        }

        .avatar {
            width: 50px;
            height: 50px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
            display: flex;
            justify-content: center;
            align-items: center;
            font-weight: 700;
            font-size: 20px;
            color: white;
            box-shadow: var(--active-glow);
        }

        .profile-info h3 {
            font-size: 16px;
            font-weight: 600;
        }

        .profile-info p {
            font-size: 12px;
            color: var(--accent-secondary);
            font-weight: 500;
        }

        .sidebar-tabs {
            display: flex;
            border-bottom: 1px solid var(--panel-border);
        }

        .tab-btn {
            flex: 1;
            padding: 14px;
            background: transparent;
            border: none;
            color: var(--text-secondary);
            font-weight: 500;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.3s ease;
            text-align: center;
        }

        .tab-btn.active {
            color: var(--text-primary);
            border-bottom: 2px solid var(--accent-secondary);
            background: rgba(255, 255, 255, 0.02);
        }

        .list-container {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
        }

        .list-section-title {
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: var(--text-secondary);
            margin-bottom: 12px;
            font-weight: 600;
        }

        .peer-item, .group-item {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-bottom: 8px;
            border: 1px solid transparent;
        }

        .peer-item:hover, .group-item:hover {
            background: rgba(255, 255, 255, 0.05);
            border-color: rgba(255, 255, 255, 0.03);
        }

        .peer-item.active, .group-item.active {
            background: rgba(138, 43, 226, 0.2);
            border-color: rgba(138, 43, 226, 0.3);
        }

        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #4f4f4f;
            display: inline-block;
        }

        .status-dot.online {
            background: #00f2fe;
            box-shadow: 0 0 8px #00f2fe;
        }

        .item-details h4 {
            font-size: 14px;
            font-weight: 500;
        }

        .item-details p {
            font-size: 11px;
            color: var(--text-secondary);
        }

        /* Sidebar Action Button */
        .sidebar-action-btn {
            margin: 16px;
            padding: 12px;
            background: linear-gradient(135deg, var(--accent-primary), rgba(138, 43, 226, 0.6));
            border: none;
            border-radius: 12px;
            color: white;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 8px;
            box-shadow: 0 4px 15px rgba(138, 43, 226, 0.3);
        }

        .sidebar-action-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(138, 43, 226, 0.5);
        }

        /* Main Chat Window */
        .chat-window {
            display: flex;
            flex-direction: column;
            height: 100%;
            background: rgba(6, 2, 15, 0.2);
            position: relative;
        }

        .chat-header {
            padding: 20px 24px;
            border-bottom: 1px solid var(--panel-border);
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(10, 7, 20, 0.3);
        }

        .active-target-info h2 {
            font-size: 18px;
            font-weight: 600;
        }

        .active-target-info p {
            font-size: 12px;
            color: var(--accent-secondary);
        }

        .chat-actions {
            display: flex;
            gap: 12px;
        }

        .action-btn {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--panel-border);
            color: var(--text-primary);
            padding: 8px 16px;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 500;
            font-size: 13px;
            transition: all 0.3s ease;
        }

        .action-btn:hover {
            background: rgba(255, 255, 255, 0.1);
        }

        .messages-container {
            flex: 1;
            overflow-y: auto;
            padding: 24px;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }

        .message-row {
            display: flex;
            width: 100%;
        }

        .message-row.incoming {
            justify-content: flex-start;
        }

        .message-row.outgoing {
            justify-content: flex-end;
        }

        .message-bubble {
            max-width: 65%;
            padding: 12px 18px;
            border-radius: 16px;
            font-size: 14px;
            line-height: 1.5;
            position: relative;
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
        }

        .incoming .message-bubble {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--panel-border);
            color: var(--text-primary);
            border-bottom-left-radius: 4px;
        }

        .outgoing .message-bubble {
            background: linear-gradient(135deg, var(--accent-primary) 0%, rgba(138, 43, 226, 0.7) 100%);
            color: white;
            border-bottom-right-radius: 4px;
        }

        .msg-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 6px;
            font-size: 10px;
            color: rgba(255, 255, 255, 0.4);
            gap: 8px;
        }

        .incoming .msg-sender {
            color: var(--accent-secondary);
            font-weight: 600;
        }

        .outgoing .msg-sender {
            color: rgba(255, 255, 255, 0.8);
            font-weight: 600;
        }

        .msg-tag {
            background: rgba(0, 242, 254, 0.15);
            color: var(--accent-secondary);
            padding: 1px 6px;
            border-radius: 8px;
            font-size: 9px;
            font-weight: 600;
            text-transform: uppercase;
        }

        /* File specific bubbles */
        .file-attachment {
            display: flex;
            align-items: center;
            gap: 12px;
            background: rgba(0, 0, 0, 0.2);
            padding: 10px;
            border-radius: 10px;
            margin-top: 4px;
            border: 1px solid rgba(255,255,255,0.05);
        }

        .file-icon {
            font-size: 24px;
        }

        .file-info {
            flex: 1;
            overflow: hidden;
        }

        .file-name {
            font-weight: 500;
            font-size: 13px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .file-download-btn {
            background: var(--accent-secondary);
            color: #0f0c1b;
            border: none;
            padding: 4px 8px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            transition: all 0.2s ease;
        }

        .file-download-btn:hover {
            transform: scale(1.05);
        }

        /* Chat Input */
        .chat-input-area {
            padding: 20px 24px;
            border-top: 1px solid var(--panel-border);
            display: flex;
            gap: 16px;
            align-items: center;
            background: rgba(10, 7, 20, 0.4);
        }

        .chat-input {
            flex: 1;
            background: rgba(0, 0, 0, 0.25);
            border: 1px solid var(--panel-border);
            border-radius: 14px;
            padding: 14px 18px;
            color: var(--text-primary);
            font-size: 14px;
            outline: none;
            transition: all 0.3s ease;
        }

        .chat-input:focus {
            border-color: var(--accent-secondary);
            box-shadow: 0 0 10px rgba(0, 242, 254, 0.1);
        }

        .send-btn {
            width: 48px;
            height: 48px;
            border-radius: 14px;
            background: linear-gradient(135deg, var(--accent-secondary), #00b8ff);
            border: none;
            color: #0c081d;
            font-size: 18px;
            cursor: pointer;
            display: flex;
            justify-content: center;
            align-items: center;
            transition: all 0.3s ease;
            box-shadow: var(--active-glow);
        }

        .send-btn:hover {
            transform: scale(1.05);
        }

        /* Group Create Modal */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            background: rgba(0, 0, 0, 0.6);
            backdrop-filter: blur(8px);
            justify-content: center;
            align-items: center;
            z-index: 1000;
        }

        .modal-content {
            background: #141029;
            border: 1px solid var(--panel-border);
            width: 450px;
            border-radius: 20px;
            padding: 28px;
            box-shadow: var(--shadow-glass);
        }

        .modal-header {
            margin-bottom: 20px;
        }

        .modal-body {
            margin-bottom: 24px;
        }

        .form-group {
            margin-bottom: 16px;
        }

        .form-group label {
            display: block;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: var(--text-secondary);
            margin-bottom: 8px;
            font-weight: 500;
        }

        .form-input {
            width: 100%;
            background: rgba(0,0,0,0.3);
            border: 1px solid var(--panel-border);
            border-radius: 10px;
            padding: 10px 14px;
            color: white;
            font-size: 14px;
            outline: none;
        }

        .form-input:focus {
            border-color: var(--accent-secondary);
        }

        .peers-checkbox-list {
            max-height: 150px;
            overflow-y: auto;
            border: 1px solid var(--panel-border);
            border-radius: 10px;
            padding: 10px;
            background: rgba(0,0,0,0.2);
        }

        .peer-checkbox-item {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 6px;
            font-size: 14px;
            cursor: pointer;
        }

        .modal-footer {
            display: flex;
            justify-content: flex-end;
            gap: 12px;
        }

        /* Drag over overlay */
        .drag-overlay {
            display: none;
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(138, 43, 226, 0.4);
            backdrop-filter: blur(12px);
            z-index: 100;
            justify-content: center;
            align-items: center;
            flex-direction: column;
            border: 4px dashed var(--accent-secondary);
            border-radius: 0 24px 24px 0;
        }

        .drag-overlay p {
            font-size: 20px;
            font-weight: 600;
            color: white;
        }

        /* Splash Screen */
        .no-chat-selected {
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            height: 100%;
            color: var(--text-secondary);
            gap: 16px;
        }

        .no-chat-selected h2 {
            color: var(--text-primary);
        }
    </style>
</head>
<body>
    <div class="app-container">
        <!-- Sidebar -->
        <div class="sidebar">
            <div class="user-profile">
                <div class="avatar" id="my-avatar">P</div>
                <div class="profile-info">
                    <h3 id="my-id">Peer Node</h3>
                    <p id="my-status">Online</p>
                </div>
            </div>

            <div class="sidebar-tabs">
                <div class="tab-btn active" id="tab-peers" onclick="switchTab('peers')">Peers</div>
                <div class="tab-btn" id="tab-groups" onclick="switchTab('groups')">Groups</div>
            </div>

            <!-- List Peers/Groups -->
            <div class="list-container" id="list-container">
                <div class="list-section-title" id="list-title">Online Peers</div>
                <div id="items-list">
                    <!-- Dynamic peer / group items -->
                </div>
            </div>

            <button class="sidebar-action-btn" onclick="openCreateGroupModal()">
                <span>+</span> Tạo Nhóm Mới
            </button>
        </div>

        <!-- Chat Area -->
        <div class="chat-window" id="chat-window">
            <div class="no-chat-selected" id="no-chat-screen">
                <div class="avatar" style="width: 80px; height: 80px; font-size: 32px;">P2P</div>
                <h2>Hệ Thống P2P Nexus Chat</h2>
                <p>Chọn một Peer hoặc Nhóm ở cột bên trái để bắt đầu chat trực tiếp</p>
            </div>

            <div style="display: none; flex-direction: column; height: 100%;" id="active-chat-screen" ondragover="handleDragOver(event)" ondragleave="handleDragLeave(event)" ondrop="handleDrop(event)">
                <!-- Drag overlay -->
                <div class="drag-overlay" id="drag-overlay">
                    <span class="file-icon" style="font-size: 64px;">📁</span>
                    <p>Thả file vào đây để gửi trực tiếp!</p>
                </div>

                <!-- Chat Header -->
                <div class="chat-header">
                    <div class="active-target-info">
                        <h2 id="chat-title">Bob</h2>
                        <p id="chat-subtitle">Direct Chat</p>
                    </div>
                    <div class="chat-actions">
                        <input type="file" id="file-input" style="display: none;" onchange="handleFileSelected(event)">
                        <button class="action-btn" onclick="document.getElementById('file-input').click()">Gửi File 📎</button>
                    </div>
                </div>

                <!-- Chat Messages -->
                <div class="messages-container" id="messages-list">
                    <!-- Messages will be rendered here -->
                </div>

                <!-- Chat Input Area -->
                <div class="chat-input-area">
                    <input type="text" class="chat-input" id="message-input" placeholder="Nhập tin nhắn... (Nhấn Enter để gửi)" onkeydown="if(event.key==='Enter') sendMessage()">
                    <button class="send-btn" onclick="sendMessage()">✈</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Create Group Modal -->
    <div class="modal" id="group-modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Tạo Nhóm Chat Mới</h3>
            </div>
            <div class="modal-body">
                <div class="form-group">
                    <label for="new-group-name">Tên Nhóm</label>
                    <input type="text" class="form-input" id="new-group-name" placeholder="Ví dụ: Team Coder">
                </div>
                <div class="form-group">
                    <label>Chọn Thành Viên</label>
                    <div class="peers-checkbox-list" id="group-peers-list">
                        <!-- Peeres checkbox -->
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="action-btn" style="background: transparent;" onclick="closeCreateGroupModal()">Hủy</button>
                <button class="action-btn" style="background: var(--accent-secondary); color: black;" onclick="createGroup()">Tạo</button>
            </div>
        </div>
    </div>

    <script>
        let currentTab = 'peers'; // 'peers' or 'groups'
        let currentTarget = null; // target id or group id
        let currentTargetName = null;
        let currentTargetType = null; // 'direct', 'group', 'broadcast'
        let myId = "";
        let messages = [];
        let peers = [];
        let groups = [];
        
        // Fetch status
        async function fetchStatus() {
            try {
                let res = await fetch('/api/status');
                let data = await res.json();
                myId = data.peer_id;
                document.getElementById('my-id').innerText = myId;
                document.getElementById('my-avatar').innerText = myId.slice(0, 2).toUpperCase();
            } catch(e) {
                console.error("Failed to fetch status:", e);
            }
        }

        // Fetch peers
        async function fetchPeers() {
            try {
                let res = await fetch('/api/peers');
                peers = await res.json();
                if (currentTab === 'peers') {
                    renderSidebarList();
                }
            } catch(e) {
                console.error("Failed to fetch peers:", e);
            }
        }

        // Fetch groups
        async function fetchGroups() {
            try {
                let res = await fetch('/api/groups');
                groups = await res.json();
                if (currentTab === 'groups') {
                    renderSidebarList();
                }
            } catch(e) {
                console.error("Failed to fetch groups:", e);
            }
        }

        // Fetch messages
        async function fetchMessages() {
            try {
                let res = await fetch('/api/messages');
                let newMessages = await res.json();
                if (JSON.stringify(newMessages) !== JSON.stringify(messages)) {
                    messages = newMessages;
                    renderChatMessages();
                }
            } catch(e) {
                console.error("Failed to fetch messages:", e);
            }
        }

        // Switch Sidebar Tab
        function switchTab(tab) {
            currentTab = tab;
            document.getElementById('tab-peers').classList.toggle('active', tab === 'peers');
            document.getElementById('tab-groups').classList.toggle('active', tab === 'groups');
            renderSidebarList();
        }

        // Render Sidebar
        function renderSidebarList() {
            let container = document.getElementById('items-list');
            let title = document.getElementById('list-title');
            container.innerHTML = "";
            
            if (currentTab === 'peers') {
                title.innerText = "Online Peers";
                
                // Add "All Network (Broadcast)" item at top
                let bcastActive = currentTargetType === 'broadcast';
                let bcastHtml = `
                    <div class="peer-item ${bcastActive ? 'active' : ''}" onclick="selectChat('all', 'Mạng Broadcast', 'broadcast')">
                        <div class="avatar" style="background: linear-gradient(135deg, #00f2fe, #4facfe); font-size:12px; width:36px; height:36px; box-shadow:none;">ALL</div>
                        <div class="item-details">
                            <h4>Broadcast Toàn Mạng</h4>
                            <p style="color:#00f2fe;">Gửi tin đến mọi peer</p>
                        </div>
                    </div>
                `;
                container.innerHTML += bcastHtml;

                peers.forEach(p => {
                    if (p.peer_id === myId) return;
                    let isActive = currentTarget === p.peer_id && currentTargetType === 'direct';
                    let statusClass = p.online ? 'online' : 'offline';
                    let statusText = p.online ? 'online' : 'offline';
                    let itemHtml = `
                        <div class="peer-item ${isActive ? 'active' : ''}" onclick="selectChat('${p.peer_id}', '${p.peer_id}', 'direct')">
                            <div class="avatar" style="width:36px; height:36px; font-size:14px;">${p.peer_id.slice(0, 2).toUpperCase()}</div>
                            <div class="item-details">
                                <h4>${p.peer_id}</h4>
                                <p><span class="status-dot ${statusClass}"></span> ${p.host}:${p.port}</p>
                            </div>
                        </div>
                    `;
                    container.innerHTML += itemHtml;
                });
            } else {
                title.innerText = "Active Groups";
                groups.forEach(g => {
                    let isActive = currentTarget === g.group_id && currentTargetType === 'group';
                    let itemHtml = `
                        <div class="group-item ${isActive ? 'active' : ''}" onclick="selectChat('${g.group_id}', '${g.name}', 'group')">
                            <div class="avatar" style="width:36px; height:36px; font-size:14px; background: linear-gradient(135deg, #f093fb, #f5576c); box-shadow:none;">G</div>
                            <div class="item-details">
                                <h4>${g.name}</h4>
                                <p>${g.members.length} members</p>
                            </div>
                        </div>
                    `;
                    container.innerHTML += itemHtml;
                });
            }
        }

        // Select active chat target
        function selectChat(id, name, type) {
            currentTarget = id;
            currentTargetName = name;
            currentTargetType = type;
            
            document.getElementById('no-chat-screen').style.display = 'none';
            document.getElementById('active-chat-screen').style.display = 'flex';
            
            document.getElementById('chat-title').innerText = name;
            if (type === 'direct') {
                document.getElementById('chat-subtitle').innerText = `Direct Chat with ${id}`;
            } else if (type === 'group') {
                document.getElementById('chat-subtitle').innerText = `Group Chat (${id})`;
            } else {
                document.getElementById('chat-subtitle').innerText = "Broadcast to all active peers";
            }
            
            renderSidebarList();
            renderChatMessages();
        }

        // Render Chat Messages
        function renderChatMessages() {
            let container = document.getElementById('messages-list');
            container.innerHTML = "";
            
            let filtered = messages.filter(m => {
                if (currentTargetType === 'direct') {
                    return (m.type === 'direct' && ((m.from === myId && m.to === currentTarget) || (m.from === currentTarget && m.to === myId))) ||
                           (m.type === 'file' && ((m.from === myId && m.to === currentTarget) || (m.from === currentTarget && m.to === myId)));
                } else if (currentTargetType === 'group') {
                    return m.type === 'group' && m.to === currentTarget;
                } else if (currentTargetType === 'broadcast') {
                    return m.type === 'broadcast';
                }
                return false;
            });
            
            filtered.forEach(m => {
                let isOutgoing = m.from === myId;
                let timeStr = new Date(m.timestamp * 1000).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
                
                let tagHtml = "";
                if (m.type === 'broadcast') tagHtml = `<span class="msg-tag">Broadcast</span>`;
                if (m.type === 'group') tagHtml = `<span class="msg-tag" style="background:rgba(245, 87, 108, 0.15); color:#f5576c;">Nhóm</span>`;
                
                let contentHtml = m.text;
                if (m.type === 'file' || (m.extra && m.extra.filename)) {
                    let filename = m.extra.filename || "file";
                    contentHtml = `
                        <div class="file-attachment">
                            <span class="file-icon">📁</span>
                            <div class="file-info">
                                <div class="file-name">${filename}</div>
                                <div style="font-size:10px; color:var(--text-secondary);">Nhấp để tải về</div>
                            </div>
                            <a href="/downloads/${encodeURIComponent(filename)}" download="${filename}" class="file-download-btn">Tải Xuống ⬇</a>
                        </div>
                    `;
                }

                let messageRow = `
                    <div class="message-row ${isOutgoing ? 'outgoing' : 'incoming'}">
                        <div class="message-bubble">
                            <div style="font-size: 11px; margin-bottom: 2px; opacity:0.8; font-weight:500;">${m.from}</div>
                            <div>${contentHtml}</div>
                            <div class="msg-meta">
                                ${tagHtml}
                                <span>${timeStr}</span>
                            </div>
                        </div>
                    </div>
                `;
                container.innerHTML += messageRow;
            });
            
            // Scroll to bottom
            container.scrollTop = container.scrollHeight;
        }

        // Send Text Message
        async function sendMessage() {
            let input = document.getElementById('message-input');
            let text = input.value.trim();
            if (!text || !currentTarget) return;
            
            input.value = "";
            
            try {
                let res = await fetch('/api/send', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        type: currentTargetType,
                        target: currentTarget,
                        text: text
                    })
                });
                
                // Immediately pull and show
                fetchMessages();
            } catch(e) {
                console.error("Failed to send message:", e);
            }
        }

        // Drag and drop event handlers
        function handleDragOver(e) {
            e.preventDefault();
            document.getElementById('drag-overlay').style.display = 'flex';
        }

        function handleDragLeave(e) {
            e.preventDefault();
            document.getElementById('drag-overlay').style.display = 'none';
        }

        function handleDrop(e) {
            e.preventDefault();
            document.getElementById('drag-overlay').style.display = 'none';
            let files = e.dataTransfer.files;
            if (files.length > 0 && currentTargetType === 'direct') {
                uploadAndSendFile(files[0]);
            } else if (currentTargetType !== 'direct') {
                alert("File transfer chỉ hỗ trợ gửi trực tiếp (Direct Chat) 1-1!");
            }
        }

        // File Selection via button click
        function handleFileSelected(e) {
            let files = e.target.files;
            if (files.length > 0 && currentTargetType === 'direct') {
                uploadAndSendFile(files[0]);
            } else if (currentTargetType !== 'direct') {
                alert("File transfer chỉ hỗ trợ gửi trực tiếp (Direct Chat) 1-1!");
            }
        }

        // Upload and send file via JSON Base64
        function uploadAndSendFile(file) {
            if (file.size > 8 * 1024 * 1024) {
                alert("File quá lớn! Giới hạn kích thước file gửi qua P2P là 8MB.");
                return;
            }
            
            let reader = new FileReader();
            reader.onload = async function(e) {
                let b64 = e.target.result.split(',')[1];
                try {
                    let res = await fetch('/api/send_file', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            target_id: currentTarget,
                            filename: file.name,
                            data: b64
                        })
                    });
                    fetchMessages();
                } catch(err) {
                    console.error("Failed to upload/send file:", err);
                }
            };
            reader.readAsDataURL(file);
        }

        // Create group modal operations
        function openCreateGroupModal() {
            document.getElementById('group-modal').style.display = 'flex';
            
            // Render peers checkboxes
            let list = document.getElementById('group-peers-list');
            list.innerHTML = "";
            
            peers.forEach(p => {
                if (p.peer_id === myId) return;
                let itemHtml = `
                    <label class="peer-checkbox-item">
                        <input type="checkbox" name="group-members" value="${p.peer_id}">
                        <span>${p.peer_id} (${p.host}:${p.port})</span>
                    </label>
                `;
                list.innerHTML += itemHtml;
            });
        }

        function closeCreateGroupModal() {
            document.getElementById('group-modal').style.display = 'none';
        }

        async function createGroup() {
            let nameInput = document.getElementById('new-group-name');
            let name = nameInput.value.trim();
            if (!name) {
                alert("Vui lòng nhập tên nhóm!");
                return;
            }
            
            let checkboxes = document.getElementsByName('group-members');
            let members = [];
            checkboxes.forEach(c => {
                if (c.checked) members.push(c.value);
            });
            
            if (members.length === 0) {
                alert("Vui lòng chọn ít nhất 1 thành viên!");
                return;
            }
            
            nameInput.value = "";
            closeCreateGroupModal();
            
            try {
                let res = await fetch('/api/create_group', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        name: name,
                        members: members
                    })
                });
                
                fetchGroups();
            } catch(e) {
                console.error("Failed to create group:", e);
            }
        }

        // Main Loop
        async function init() {
            await fetchStatus();
            await fetchPeers();
            await fetchGroups();
            await fetchMessages();
            
            // Loop polls
            setInterval(async () => {
                await fetchPeers();
                await fetchGroups();
                await fetchMessages();
            }, 1000);
        }

        window.onload = init;
    </script>
</body>
</html>
"""


class WebGUIRequestHandler(BaseHTTPRequestHandler):
    node: PeerNode

    def log_message(self, format, *args):
        # Prevent default logging to console to keep CLI clean
        pass

    def do_GET(self):
        url_path = self.path
        if url_path == "/" or url_path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_CONTENT.encode("utf-8"))
            return

        elif url_path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            status = {
                "peer_id": self.node.peer_id,
                "host": self.node.host,
                "port": self.node.port,
                "bootstrap_host": self.node.bootstrap_host,
                "bootstrap_port": self.node.bootstrap_port,
            }
            self.wfile.write(json.dumps(status).encode("utf-8"))
            return

        elif url_path == "/api/peers":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(self.node.registry.list_peers()).encode("utf-8"))
            return

        elif url_path == "/api/groups":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(self.node.groups.list_groups()).encode("utf-8"))
            return

        elif url_path == "/api/messages":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(self.node.message_log).encode("utf-8"))
            return

        elif url_path.startswith("/downloads/"):
            # Serve file from downloads
            filename = urllib.parse.unquote(url_path[len("/downloads/") :])
            filepath = os.path.join("downloads", filename)
            if os.path.exists(filepath) and os.path.isfile(filepath):
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
                self.end_headers()
                with open(filepath, "rb") as f:
                    self.wfile.write(f.read())
                return
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"File not found")
                return

        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"Not Found")

    def do_POST(self):
        url_path = self.path
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            data = json.loads(body)
        except Exception:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Bad Request")
            return

        if url_path == "/api/send":
            mtype = data.get("type")
            target = data.get("target")
            text = data.get("text", "")

            if mtype == "direct":
                self.node.send_direct(target, text)
            elif mtype == "group":
                self.node.send_group(target, text)
            elif mtype == "broadcast":
                self.node.send_broadcast(text)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
            return

        elif url_path == "/api/send_file":
            target_id = data.get("target_id")
            filename = data.get("filename")
            b64_data = data.get("data")

            if target_id and filename and b64_data:
                self.node.send_file_data(target_id, filename, b64_data)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
            return

        elif url_path == "/api/create_group":
            name = data.get("name")
            members = data.get("members", [])

            gid = self.node.create_group(name, members)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "group_id": gid}).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()


def start_web_server(node: PeerNode) -> None:
    # Set the static reference in request handler
    class ThreadedHandler(WebGUIRequestHandler):
        pass

    ThreadedHandler.node = node

    gui_port = node.port + 1000

    def run():
        # Bind to localhost specifically for security
        server = HTTPServer(("127.0.0.1", gui_port), ThreadedHandler)
        node._out(f"[system] Web GUI available at http://127.0.0.1:{gui_port}")
        # Automatically launch default web browser
        try:
            webbrowser.open(f"http://127.0.0.1:{gui_port}")
        except Exception:
            pass
        server.serve_forever()

    threading.Thread(target=run, daemon=True).start()
