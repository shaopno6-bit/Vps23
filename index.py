import os, json, logging, requests, random, string, re, asyncio, threading, time, zipfile, shutil, uuid, subprocess, sys
from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
import psutil
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or os.urandom(32)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
TEMPLATES = {'admin.html': '<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>Admin | SHAPPNO HOSTING</title>\n    <script src="https://cdn.tailwindcss.com"></script>\n    <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>\n    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">\n    <style>\n        body { background-color: #0a0c12; color: #ffffff; font-family: \'Segoe UI\', sans-serif; }\n        .glass { background: rgba(18, 20, 28, 0.8); backdrop-filter: blur(10px); }\n        .gradient-border { border: 1px solid rgba(59, 130, 246, 0.3); }\n        .pulse { animation: pulse 2s infinite; }\n        @keyframes pulse {\n            0%, 100% { opacity: 1; }\n            50% { opacity: 0.5; }\n        }\n        .hover-glow:hover { box-shadow: 0 0 20px rgba(59, 130, 246, 0.3); }\n        input[type="range"] {\n            -webkit-appearance: none;\n            height: 8px;\n            border-radius: 4px;\n            background: linear-gradient(to right, #10b981, #f59e0b, #ef4444);\n            outline: none;\n        }\n        input[type="range"]::-webkit-slider-thumb {\n            -webkit-appearance: none;\n            width: 20px;\n            height: 20px;\n            border-radius: 50%;\n            background: #3b82f6;\n            cursor: pointer;\n            border: 2px solid white;\n        }\n    </style>\n\n<style id="modern-hosting-ui">\n:root{--bg:#080d1b;--surface:#111a2e;--surface2:#17233b;--line:rgba(148,163,184,.18);--text:#eaf0ff;--muted:#9aa9c4;--accent:#00c2d7;--accent2:#8b5cf6;--radius:18px}\nhtml{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 12% 0%,rgba(0,194,215,.16),transparent 38%),radial-gradient(ellipse at 90% 10%,rgba(139,92,246,.12),transparent 32%),#080d1b!important;color:var(--text)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,\'Segoe UI\',sans-serif!important}\n.container,.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container{border-radius:var(--radius)!important}\n.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container,[class*=card]{background:linear-gradient(145deg,rgba(23,35,59,.96),rgba(15,24,42,.96))!important;border:1px solid var(--line)!important;box-shadow:0 18px 48px rgba(0,0,0,.24)!important}\nbutton,.btn,a.btn,input[type=submit]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}\nbutton:hover,.btn:hover,input[type=submit]:hover{transform:translateY(-2px);filter:brightness(1.09);box-shadow:0 8px 24px rgba(124,92,255,.22)}\nbutton,.btn-primary,input[type=submit],.primary-btn{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}\ninput,select,textarea{background:#0b1426!important;color:#edf3ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}input:focus,select:focus,textarea:focus{outline:none!important;border-color:#7c5cff!important;box-shadow:0 0 0 3px rgba(0,194,215,.16)!important}\na{color:#8eabff}table{border-color:var(--line)!important}th{color:#b8c7e5!important}td{border-color:var(--line)!important}\n::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:10px}\n@media(max-width:700px){.container{width:94%!important;padding-left:12px!important;padding-right:12px!important}.card,.panel{padding:16px!important}}\n</style>\n</head>\n<body class="bg-[#0a0c12] text-white">\n\n    <!-- Header -->\n    <header class="bg-[#0e1018] border-b border-blue-900/30 px-6 py-4 flex justify-between items-center sticky top-0 z-10 backdrop-blur-sm">\n        <div class="flex items-center gap-3">\n            <div class="w-12 h-12 bg-gradient-to-br from-blue-600 to-blue-400 rounded-xl flex items-center justify-center shadow-lg hover-glow transition">\n                <i class="fas fa-cloud-upload-alt text-xl text-white"></i>\n            </div>\n            <div>\n                <h1 class="text-xl font-bold">SHAPPNO <span class="text-blue-400">HOSTING</span></h1>\n                <p class="text-xs text-gray-500">Admin Control Panel</p>\n            </div>\n        </div>\n        <div class="flex items-center gap-4">\n            <span class="text-sm text-gray-400 bg-[#1a1d27] px-3 py-1 rounded-full">\n                <i class="fas fa-user-shield mr-1"></i> admin\n            </span>\n            <a href="/logout" class="text-red-400 hover:text-red-300 transition bg-red-500/10 px-3 py-1 rounded-full">\n                <i class="fas fa-sign-out-alt"></i> Logout\n            </a>\n        </div>\n    </header>\n\n    <div class="container mx-auto p-6 max-w-7xl">\n        \n        <!-- Stats Cards -->\n        <div class="grid grid-cols-1 md:grid-cols-4 gap-5 mb-8">\n            <div class="bg-[#12141c] rounded-xl gradient-border p-5 hover-glow transition">\n                <div class="flex items-center justify-between">\n                    <div>\n                        <p class="text-gray-400 text-sm">Total Users</p>\n                        <p class="text-3xl font-bold" id="totalUsers">{{ users|length }}</p>\n                    </div>\n                    <div class="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">\n                        <i class="fas fa-users text-xl text-blue-400"></i>\n                    </div>\n                </div>\n            </div>\n            <div class="bg-[#12141c] rounded-xl border border-green-500/20 p-5 hover-glow transition">\n                <div class="flex items-center justify-between">\n                    <div>\n                        <p class="text-gray-400 text-sm">Total Servers</p>\n                        <p class="text-3xl font-bold" id="totalServers">{{ total_servers }}</p>\n                    </div>\n                    <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">\n                        <i class="fas fa-server text-xl text-green-400"></i>\n                    </div>\n                </div>\n            </div>\n            <div class="bg-[#12141c] rounded-xl border border-yellow-500/20 p-5 hover-glow transition">\n                <div class="flex items-center justify-between">\n                    <div>\n                        <p class="text-gray-400 text-sm">Running</p>\n                        <p class="text-3xl font-bold text-yellow-400" id="totalRunning">{{ total_running }}</p>\n                    </div>\n                    <div class="w-12 h-12 bg-yellow-500/20 rounded-lg flex items-center justify-center">\n                        <i class="fas fa-play-circle text-xl text-yellow-400 pulse"></i>\n                    </div>\n                </div>\n            </div>\n            <div class="bg-[#12141c] rounded-xl border border-purple-500/20 p-5 hover-glow transition">\n                <div class="flex items-center justify-between">\n                    <div>\n                        <p class="text-gray-400 text-sm">Stopped</p>\n                        <p class="text-3xl font-bold text-purple-400" id="totalStopped">{{ total_servers - total_running }}</p>\n                    </div>\n                    <div class="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">\n                        <i class="fas fa-stop-circle text-xl text-purple-400"></i>\n                    </div>\n                </div>\n            </div>\n        </div>\n\n        <!-- Create Server Form -->\n        <div class="bg-[#12141c] rounded-xl gradient-border p-6 mb-8 hover-glow transition">\n            <h2 class="text-xl font-bold mb-4 flex items-center gap-2">\n                <i class="fas fa-plus-circle text-blue-400"></i> Create New Server\n            </h2>\n            \n            <div class="grid grid-cols-1 md:grid-cols-3 gap-4" id="createForm">\n                <!-- Basic Info -->\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">Username *</label>\n                    <input type="text" id="newUsername" placeholder="Enter username" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                </div>\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">Password *</label>\n                    <input type="text" id="newPassword" placeholder="Enter password" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                </div>\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">Server Type</label>\n                    <select id="serverType" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                        <option value="python">🐍 Python Bot</option>\n                        <option value="node">💚 Node.js</option>\n                        <option value="static">📄 Static Website</option>\n                    </select>\n                </div>\n                \n                <!-- Resources -->\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">RAM</label>\n                    <select id="ram" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                        <option value="128MB">128 MB</option>\n                        <option value="256MB">256 MB</option>\n                        <option value="512MB" selected>512 MB</option>\n                        <option value="1GB">1 GB</option>\n                        <option value="2GB">2 GB</option>\n                        <option value="4GB">4 GB</option>\n                    </select>\n                </div>\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">Disk Space</label>\n                    <select id="disk" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                        <option value="512MB">512 MB</option>\n                        <option value="1GB" selected>1 GB</option>\n                        <option value="2GB">2 GB</option>\n                        <option value="5GB">5 GB</option>\n                        <option value="10GB">10 GB</option>\n                    </select>\n                </div>\n                <div>\n                    <label class="block text-xs text-gray-500 mb-1">Expiry (Days)</label>\n                    <input type="number" id="expiryDays" placeholder="30" value="30" min="1" max="365"\n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-white focus:border-blue-500 outline-none transition">\n                </div>\n\n                <!-- CPU Rate Limit -->\n                <div class="md:col-span-3">\n                    <label class="block text-xs text-gray-500 mb-2 flex items-center gap-2">\n                        <i class="fas fa-tachometer-alt text-blue-400"></i> \n                        CPU Rate Limit: <span id="cpuLimitValue" class="text-blue-400 font-bold">80%</span>\n                    </label>\n                    <div class="flex items-center gap-4">\n                        <input type="range" id="cpuLimit" min="10" max="100" value="80" \n                            class="w-full" oninput="document.getElementById(\'cpuLimitValue\').innerText = this.value + \'%\'">\n                        <div class="flex gap-2">\n                            <button onclick="setQuickCPU(30)" class="bg-green-600/20 hover:bg-green-600 px-2 py-1 rounded text-xs text-green-400 transition">30%</button>\n                            <button onclick="setQuickCPU(50)" class="bg-yellow-600/20 hover:bg-yellow-600 px-2 py-1 rounded text-xs text-yellow-400 transition">50%</button>\n                            <button onclick="setQuickCPU(80)" class="bg-blue-600/20 hover:bg-blue-600 px-2 py-1 rounded text-xs text-blue-400 transition">80%</button>\n                            <button onclick="setQuickCPU(100)" class="bg-red-600/20 hover:bg-red-600 px-2 py-1 rounded text-xs text-red-400 transition">100%</button>\n                        </div>\n                    </div>\n                    <p class="text-gray-600 text-xs mt-2">\n                        <i class="fas fa-info-circle mr-1"></i>\n                        Server will auto-stop if CPU usage exceeds this limit (10-second average)\n                    </p>\n                </div>\n            </div>\n\n            <!-- Quick Template Buttons -->\n            <div class="mt-5 flex flex-wrap gap-2">\n                <span class="text-xs text-gray-500 flex items-center mr-2">\n                    <i class="fas fa-bolt mr-1"></i> Quick Templates:\n                </span>\n                <button onclick="quickTemplate(\'discord\')" \n                    class="bg-indigo-600/20 hover:bg-indigo-600/40 px-3 py-1.5 rounded-lg text-xs transition border border-indigo-500/30">\n                    🤖 Discord Bot\n                </button>\n                <button onclick="quickTemplate(\'telegram\')" \n                    class="bg-blue-600/20 hover:bg-blue-600/40 px-3 py-1.5 rounded-lg text-xs transition border border-blue-500/30">\n                    📨 Telegram Bot\n                </button>\n                <button onclick="quickTemplate(\'flask\')" \n                    class="bg-green-600/20 hover:bg-green-600/40 px-3 py-1.5 rounded-lg text-xs transition border border-green-500/30">\n                    🌐 Flask App\n                </button>\n                <button onclick="quickTemplate(\'node\')" \n                    class="bg-yellow-600/20 hover:bg-yellow-600/40 px-3 py-1.5 rounded-lg text-xs transition border border-yellow-500/30">\n                    💚 Node.js App\n                </button>\n            </div>\n\n            <button onclick="createServer()" \n                class="mt-5 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-600 px-6 py-2.5 rounded-lg font-bold transition transform hover:scale-105 flex items-center gap-2 shadow-lg">\n                <i class="fas fa-check"></i> Create Server\n            </button>\n        </div>\n\n        <!-- Users & Servers List -->\n        <div class="bg-[#12141c] rounded-xl gradient-border overflow-hidden">\n            <div class="p-5 border-b border-gray-800 flex justify-between items-center">\n                <div>\n                    <h2 class="text-xl font-bold"><i class="fas fa-list mr-2"></i>User & Server List</h2>\n                    <p class="text-gray-500 text-xs mt-1">Manage all users and their servers</p>\n                </div>\n                <button onclick="location.reload()" class="bg-gray-700 hover:bg-gray-600 px-3 py-1.5 rounded-lg text-xs transition">\n                    <i class="fas fa-sync-alt mr-1"></i> Refresh\n                </button>\n            </div>\n            \n            <div class="overflow-x-auto">\n                <table class="w-full">\n                    <thead class="bg-[#0c0e14]">\n                        <tr class="text-left text-gray-400 text-sm">\n                            <th class="p-4">User</th>\n                            <th class="p-4">Password</th>\n                            <th class="p-4">Server Link</th>\n                            <th class="p-4">Config</th>\n                            <th class="p-4">CPU Limit</th>\n                            <th class="p-4">Status</th>\n                            <th class="p-4">Expiry</th>\n                            <th class="p-4">Actions</th>\n                        </tr>\n                    </thead>\n                    <tbody>\n                        {% if users|length == 0 %}\n                        <tr>\n                            <td colspan="8" class="p-8 text-center text-gray-500">\n                                <i class="fas fa-inbox text-3xl mb-3 block"></i>\n                                No users found. Create your first server!\n                            </td>\n                        </tr>\n                        {% endif %}\n                        \n                        {% for user in users %}\n                            {% for server in user.servers %}\n                            <tr class="border-b border-gray-800 hover:bg-[#1a1d27] transition">\n                                <!-- User Info -->\n                                <td class="p-4">\n                                    <div class="flex items-center gap-2">\n                                        <div class="w-8 h-8 bg-blue-500/20 rounded-full flex items-center justify-center">\n                                            <span class="text-xs font-bold text-blue-400">{{ user.username[0] | upper }}</span>\n                                        </div>\n                                        <span class="font-mono text-sm">{{ user.username }}</span>\n                                    </div>\n                                </td>\n                                \n                                <!-- Password -->\n                                <td class="p-4">\n                                    <div class="flex items-center gap-2">\n                                        <span class="text-gray-400 text-sm font-mono" id="pass-{{ server.server_id }}">••••••••</span>\n                                        <button onclick="togglePassword(\'{{ server.server_id }}\', \'{{ user.password }}\')" \n                                            class="text-gray-500 hover:text-gray-300 text-xs">\n                                            <i class="fas fa-eye"></i>\n                                        </button>\n                                    </div>\n                                </td>\n                                \n                                <!-- Server Link -->\n                                <td class="p-4">\n                                    <a href="{{ server.login_url }}" target="_blank" \n                                        class="text-blue-400 hover:text-blue-300 text-sm flex items-center gap-1">\n                                        <i class="fas fa-external-link-alt text-xs"></i>\n                                        {{ server.server_id[:12] }}...\n                                    </a>\n                                </td>\n                                \n                                <!-- Config -->\n                                <td class="p-4 text-xs">\n                                    <span class="bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded-full">{{ server.type }}</span>\n                                    <span class="text-gray-500 mx-1">|</span>\n                                    <span class="text-gray-400">{{ server.ram }}</span>\n                                    <span class="text-gray-500 mx-1">|</span>\n                                    <span class="text-gray-400">{{ server.disk }}</span>\n                                </td>\n                                \n                                <!-- CPU Limit -->\n                                <td class="p-4">\n                                    <div class="flex items-center gap-2">\n                                        <div class="w-16 bg-gray-800 rounded-full h-2 overflow-hidden">\n                                            <div class="h-full rounded-full transition-all duration-300" \n                                                style="width: {{ server.cpu_limit | default(80) }}%; \n                                                    background: {% if server.cpu_limit | default(80) <= 30 %}#10b981\n                                                    {% elif server.cpu_limit | default(80) <= 60 %}#f59e0b\n                                                    {% elif server.cpu_limit | default(80) <= 80 %}#f97316\n                                                    {% else %}#ef4444{% endif %};">\n                                            </div>\n                                        </div>\n                                        <span class="text-xs font-bold \n                                            {% if server.cpu_limit | default(80) <= 30 %}text-green-400\n                                            {% elif server.cpu_limit | default(80) <= 60 %}text-yellow-400\n                                            {% elif server.cpu_limit | default(80) <= 80 %}text-orange-400\n                                            {% else %}text-red-400{% endif %}">\n                                            {{ server.cpu_limit | default(80) }}%\n                                        </span>\n                                        <button onclick="changeCPULimit(\'{{ server.server_id }}\', {{ server.cpu_limit | default(80) }})" \n                                            class="text-gray-500 hover:text-blue-400 text-xs" title="Change CPU Limit">\n                                            <i class="fas fa-edit"></i>\n                                        </button>\n                                    </div>\n                                </td>\n                                \n                                <!-- Status -->\n                                <td class="p-4">\n                                    {% if server.rate_limit_exceeded %}\n                                    <span class="px-2 py-1 rounded-full text-xs bg-orange-500/20 text-orange-400 flex items-center gap-1 w-fit">\n                                        <i class="fas fa-exclamation-triangle"></i> Rate Limited\n                                    </span>\n                                    {% elif server.status == \'running\' %}\n                                    <span class="px-2 py-1 rounded-full text-xs bg-green-500/20 text-green-400 flex items-center gap-1 w-fit">\n                                        <i class="fas fa-circle text-[6px]"></i> Running\n                                    </span>\n                                    {% else %}\n                                    <span class="px-2 py-1 rounded-full text-xs bg-red-500/20 text-red-400 flex items-center gap-1 w-fit">\n                                        <i class="fas fa-circle text-[6px]"></i> Stopped\n                                    </span>\n                                    {% endif %}\n                                </td>\n                                \n                                <!-- Expiry -->\n                                <td class="p-4">\n                                    <span class="text-yellow-400 text-xs">\n                                        <i class="far fa-calendar-alt mr-1"></i>\n                                        {{ server.expiry[:10] if server.expiry else \'N/A\' }}\n                                    </span>\n                                </td>\n                                \n                                <!-- Actions -->\n                                <td class="p-4">\n                                    <div class="flex gap-2">\n                                        <button onclick="changeCPULimit(\'{{ server.server_id }}\', {{ server.cpu_limit | default(80) }})" \n                                            class="text-blue-400 hover:text-blue-300 text-sm bg-blue-500/10 px-2 py-1 rounded transition"\n                                            title="Change CPU Limit">\n                                            <i class="fas fa-tachometer-alt"></i>\n                                        </button>\n                                        <button onclick="deleteServer(\'{{ user.username }}\', \'{{ server.server_id }}\')" \n                                            class="text-red-400 hover:text-red-300 text-sm bg-red-500/10 px-2 py-1 rounded transition"\n                                            title="Delete Server">\n                                            <i class="fas fa-trash"></i>\n                                        </button>\n                                    </div>\n                                </td>\n                            </tr>\n                            {% endfor %}\n                        {% endfor %}\n                    </tbody>\n                </table>\n            </div>\n        </div>\n    </div>\n\n    <script>\n        // Quick CPU Preset\n        function setQuickCPU(value) {\n            document.getElementById(\'cpuLimit\').value = value;\n            document.getElementById(\'cpuLimitValue\').innerText = value + \'%\';\n        }\n\n        // Quick Template\n        function quickTemplate(type) {\n            document.getElementById(\'serverType\').value = \'python\';\n            \n            if (type === \'discord\') {\n                document.getElementById(\'newUsername\').value = \'discord_bot_\' + Math.random().toString(36).substr(2, 4);\n                document.getElementById(\'ram\').value = \'256MB\';\n                document.getElementById(\'cpuLimit\').value = 50;\n                document.getElementById(\'cpuLimitValue\').innerText = \'50%\';\n            } else if (type === \'telegram\') {\n                document.getElementById(\'newUsername\').value = \'telegram_bot_\' + Math.random().toString(36).substr(2, 4);\n                document.getElementById(\'ram\').value = \'128MB\';\n                document.getElementById(\'cpuLimit\').value = 30;\n                document.getElementById(\'cpuLimitValue\').innerText = \'30%\';\n            } else if (type === \'flask\') {\n                document.getElementById(\'newUsername\').value = \'flask_app_\' + Math.random().toString(36).substr(2, 4);\n                document.getElementById(\'ram\').value = \'512MB\';\n                document.getElementById(\'cpuLimit\').value = 80;\n                document.getElementById(\'cpuLimitValue\').innerText = \'80%\';\n            } else if (type === \'node\') {\n                document.getElementById(\'serverType\').value = \'node\';\n                document.getElementById(\'newUsername\').value = \'node_app_\' + Math.random().toString(36).substr(2, 4);\n                document.getElementById(\'ram\').value = \'256MB\';\n                document.getElementById(\'cpuLimit\').value = 60;\n                document.getElementById(\'cpuLimitValue\').innerText = \'60%\';\n            }\n            \n            document.getElementById(\'newPassword\').value = generatePassword();\n        }\n\n        // Generate Random Password\n        function generatePassword() {\n            const chars = \'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789\';\n            let password = \'\';\n            for (let i = 0; i < 12; i++) {\n                password += chars.charAt(Math.floor(Math.random() * chars.length));\n            }\n            return password;\n        }\n\n        // Toggle Password\n        function togglePassword(serverId, password) {\n            const passElement = document.getElementById(\'pass-\' + serverId);\n            if (passElement.innerText === \'••••••••\') {\n                passElement.innerText = password;\n            } else {\n                passElement.innerText = \'••••••••\';\n            }\n        }\n\n        // Change CPU Limit\n        function changeCPULimit(serverId, currentLimit) {\n            Swal.fire({\n                title: \'Change CPU Rate Limit\',\n                text: `Current limit: ${currentLimit}%`,\n                input: \'range\',\n                inputAttributes: {\n                    min: \'10\',\n                    max: \'100\',\n                    step: \'5\'\n                },\n                inputValue: currentLimit,\n                background: \'#12141c\',\n                color: \'#fff\',\n                confirmButtonColor: \'#3b82f6\',\n                showCancelButton: true,\n                inputValue: currentLimit,\n                didOpen: () => {\n                    const range = Swal.getInput();\n                    const valueDisplay = document.createElement(\'span\');\n                    valueDisplay.style.cssText = \'display:block;text-align:center;font-size:2em;font-weight:bold;color:#3b82f6;margin-top:10px;\';\n                    valueDisplay.textContent = range.value + \'%\';\n                    range.parentNode.insertBefore(valueDisplay, range.nextSibling);\n                    \n                    range.addEventListener(\'input\', () => {\n                        valueDisplay.textContent = range.value + \'%\';\n                    });\n                }\n            }).then((result) => {\n                if (result.isConfirmed) {\n                    const newLimit = result.value;\n                    fetch(`/admin/set_rate_limit/${serverId}`, {\n                        method: \'POST\',\n                        headers: {\'Content-Type\': \'application/json\'},\n                        body: JSON.stringify({cpu_limit: parseInt(newLimit)})\n                    })\n                    .then(r => r.json())\n                    .then(data => {\n                        if (data.success) {\n                            Swal.fire({\n                                title: \'Updated!\',\n                                html: `CPU Limit set to <strong>${newLimit}%</strong>`,\n                                icon: \'success\',\n                                background: \'#12141c\',\n                                color: \'#fff\'\n                            });\n                            setTimeout(() => location.reload(), 1000);\n                        } else {\n                            Swal.fire(\'Error\', data.error, \'error\');\n                        }\n                    });\n                }\n            });\n        }\n\n        // Create Server\n        function createServer() {\n            const data = {\n                username: document.getElementById(\'newUsername\').value.trim(),\n                password: document.getElementById(\'newPassword\').value.trim(),\n                server_type: document.getElementById(\'serverType\').value,\n                ram: document.getElementById(\'ram\').value,\n                disk: document.getElementById(\'disk\').value,\n                expiry_days: parseInt(document.getElementById(\'expiryDays\').value) || 30,\n                cpu_limit: parseInt(document.getElementById(\'cpuLimit\').value) || 80\n            };\n            \n            if (!data.username || !data.password) {\n                Swal.fire({\n                    title: \'Error\',\n                    text: \'Username and password are required!\',\n                    icon: \'error\',\n                    background: \'#12141c\',\n                    color: \'#fff\'\n                });\n                return;\n            }\n            \n            if (data.cpu_limit < 10 || data.cpu_limit > 100) {\n                Swal.fire({\n                    title: \'Error\',\n                    text: \'CPU limit must be between 10% and 100%!\',\n                    icon: \'error\',\n                    background: \'#12141c\',\n                    color: \'#fff\'\n                });\n                return;\n            }\n            \n            Swal.fire({\n                title: \'Creating Server...\',\n                html: \'Please wait...\',\n                allowOutsideClick: false,\n                didOpen: () => {\n                    Swal.showLoading();\n                },\n                background: \'#12141c\',\n                color: \'#fff\'\n            });\n            \n            fetch(\'/admin/create_server\', {\n                method: \'POST\',\n                headers: {\'Content-Type\': \'application/json\'},\n                body: JSON.stringify(data)\n            })\n            .then(res => res.json())\n            .then(data => {\n                if (data.success) {\n                    Swal.fire({\n                        title: \'🎉 Server Created!\',\n                        html: `\n                            <div class="text-left space-y-2">\n                                <p><strong>Username:</strong> ${data.username}</p>\n                                <p><strong>Password:</strong> ${data.password}</p>\n                                <p><strong>CPU Limit:</strong> ${data.cpu_limit || \'80\'}%</p>\n                                <p><strong>Login URL:</strong> <a href="${data.login_url}" target="_blank" class="text-blue-400">${data.login_url}</a></p>\n                                <p><strong>Host:</strong> ${data.hostname}</p>\n                            </div>\n                        `,\n                        icon: \'success\',\n                        background: \'#12141c\',\n                        color: \'#fff\',\n                        confirmButtonColor: \'#3b82f6\'\n                    });\n                    \n                    // Clear form\n                    document.getElementById(\'newUsername\').value = \'\';\n                    document.getElementById(\'newPassword\').value = \'\';\n                    document.getElementById(\'cpuLimit\').value = 80;\n                    document.getElementById(\'cpuLimitValue\').innerText = \'80%\';\n                    \n                    setTimeout(() => location.reload(), 3000);\n                } else {\n                    Swal.fire(\'Error\', data.error || \'Something went wrong\', \'error\');\n                }\n            })\n            .catch(err => {\n                Swal.fire(\'Error\', \'Could not connect to server\', \'error\');\n            });\n        }\n        \n        // Delete Server\n        function deleteServer(username, serverId) {\n            Swal.fire({\n                title: \'Delete Server?\',\n                html: `\n                    <p>Are you sure you want to delete this server?</p>\n                    <p class="text-red-400 text-sm mt-2"><strong>User:</strong> ${username}</p>\n                    <p class="text-red-400 text-sm"><strong>Server ID:</strong> ${serverId}</p>\n                    <p class="text-yellow-400 text-xs mt-3">⚠️ This will delete all files and cannot be undone!</p>\n                `,\n                icon: \'warning\',\n                background: \'#12141c\',\n                color: \'#fff\',\n                showCancelButton: true,\n                confirmButtonColor: \'#ef4444\',\n                cancelButtonColor: \'#374151\',\n                confirmButtonText: \'Yes, delete it!\'\n            }).then((result) => {\n                if (result.isConfirmed) {\n                    fetch(`/admin/delete_server/${username}/${serverId}`, {method: \'POST\'})\n                        .then(() => {\n                            Swal.fire({\n                                title: \'Deleted!\',\n                                text: \'Server has been deleted.\',\n                                icon: \'success\',\n                                background: \'#12141c\',\n                                color: \'#fff\'\n                            });\n                            setTimeout(() => location.reload(), 1000);\n                        });\n                }\n            });\n        }\n\n        // Auto refresh stats\n        function refreshStats() {\n            location.reload();\n        }\n        \n        // Shortcut keys\n        document.addEventListener(\'keydown\', function(e) {\n            if (e.ctrlKey && e.key === \'r\') {\n                e.preventDefault();\n                location.reload();\n            }\n            if (e.ctrlKey && e.key === \'n\') {\n                e.preventDefault();\n                document.getElementById(\'newUsername\').focus();\n            }\n        });\n    </script>\n</body>\n</html>', 'home.html': '<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>SHAPPNO HOSTING | Panel</title>\n    <script src="https://cdn.tailwindcss.com"></script>\n    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">\n    <style>\n        body { background-color: #0c0e14; color: #fff; font-family: \'Segoe UI\', sans-serif; }\n        .console-box { background:#0a0a0a; font-family:\'Courier New\',monospace; height:420px; overflow-y:auto; padding:15px; color:#e0e0e0; border:1px solid #2a2a2a; border-radius:10px; font-size:13px; white-space:pre-wrap; line-height:1.5; }\n        .console-box::-webkit-scrollbar { width:6px; }\n        .console-box::-webkit-scrollbar-track { background:#1a1a1a; }\n        .console-box::-webkit-scrollbar-thumb { background:#3b82f6; border-radius:3px; }\n        .tab-active { color:#3b82f6; border-bottom:2px solid #3b82f6; font-weight:600; }\n        \n        .toast-container { position:fixed; bottom:20px; right:20px; z-index:9999; display:flex; flex-direction:column; gap:10px; }\n        .toast { background:#1a1d27; border:1px solid #2a2d37; border-radius:12px; padding:14px 18px; min-width:300px; max-width:380px; display:flex; align-items:center; gap:12px; animation:slideIn 0.3s ease-out; box-shadow:0 10px 40px rgba(0,0,0,0.5); }\n        .toast.success { border-left:4px solid #10b981; }\n        .toast.error { border-left:4px solid #ef4444; }\n        .toast.info { border-left:4px solid #3b82f6; }\n        .toast.warning { border-left:4px solid #f59e0b; }\n        @keyframes slideIn { from{transform:translateX(400px);opacity:0} to{transform:translateX(0);opacity:1} }\n        @keyframes slideOut { from{transform:translateX(0);opacity:1} to{transform:translateX(400px);opacity:0} }\n        \n        .spinner { width:20px;height:20px;border:3px solid #2a2d37;border-top:3px solid #3b82f6;border-radius:50%;animation:spin 0.8s linear infinite;flex-shrink:0; }\n        @keyframes spin { to{transform:rotate(360deg)} }\n        \n        .stat-card { background:#12141c; border:1px solid #1e2130; border-radius:12px; padding:14px; transition:all 0.3s; }\n        .stat-card:hover { border-color:#3b82f6; }\n        .btn { transition:all 0.2s; font-weight:600; font-size:13px; }\n        .btn:active { transform:scale(0.95); }\n        \n        .status-dot { display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:4px;vertical-align:middle;position:relative;top:-1px; }\n        \n        .dropdown { position:relative; display:inline-block; }\n        .dropdown-menu {\n            position:absolute; right:0; top:100%; background:#1a1d27; border:1px solid #2a2d37;\n            border-radius:8px; min-width:140px; z-index:100; display:none; box-shadow:0 10px 30px rgba(0,0,0,0.5);\n        }\n        .dropdown-menu.show { display:block; }\n        .dropdown-menu button {\n            display:block; width:100%; text-align:left; padding:8px 14px; font-size:12px;\n            color:#d1d5db; transition:all 0.2s; border:none; background:none; cursor:pointer;\n        }\n        .dropdown-menu button:hover { background:#252836; color:#fff; }\n        .dropdown-menu button:first-child { border-radius:8px 8px 0 0; }\n        .dropdown-menu button:last-child { border-radius:0 0 8px 8px; }\n        .dropdown-menu button i { width:16px; margin-right:8px; }\n        \n        .folder-link { cursor:pointer; color:#eab308; }\n        .folder-link:hover { text-decoration:underline; }\n\n        .github-card { background:#12141c; border:1px solid #2a2d37; border-radius:12px; padding:20px; }\n        .github-card:hover { border-color:#3b82f6; }\n        .mini-terminal { \n            background:#0b0b0e; font-family:\'Courier New\',monospace; \n            height:180px; overflow-y:auto; padding:12px; color:#a0a0a0; \n            border:1px solid #222; border-radius:8px; font-size:11px; \n            white-space:pre-wrap; line-height:1.4; \n        }\n        .mini-terminal::-webkit-scrollbar { width:4px; }\n        .mini-terminal::-webkit-scrollbar-track { background:#111; }\n        .mini-terminal::-webkit-scrollbar-thumb { background:#f59e0b; border-radius:2px; }\n\n        .profile-card {\n            background:#12141c;\n            border:1px solid #2a2d37;\n            border-radius:16px;\n            padding:24px;\n            width:380px;\n            margin:0 auto;\n        }\n    </style>\n\n<style id="modern-hosting-ui">\n:root{--bg:#080d1b;--surface:#111a2e;--surface2:#17233b;--line:rgba(148,163,184,.18);--text:#eaf0ff;--muted:#9aa9c4;--accent:#00c2d7;--accent2:#8b5cf6;--radius:18px}\nhtml{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 12% 0%,rgba(0,194,215,.16),transparent 38%),radial-gradient(ellipse at 90% 10%,rgba(139,92,246,.12),transparent 32%),#080d1b!important;color:var(--text)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,\'Segoe UI\',sans-serif!important}\n.container,.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container{border-radius:var(--radius)!important}\n.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container,[class*=card]{background:linear-gradient(145deg,rgba(23,35,59,.96),rgba(15,24,42,.96))!important;border:1px solid var(--line)!important;box-shadow:0 18px 48px rgba(0,0,0,.24)!important}\nbutton,.btn,a.btn,input[type=submit]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}\nbutton:hover,.btn:hover,input[type=submit]:hover{transform:translateY(-2px);filter:brightness(1.09);box-shadow:0 8px 24px rgba(124,92,255,.22)}\nbutton,.btn-primary,input[type=submit],.primary-btn{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}\ninput,select,textarea{background:#0b1426!important;color:#edf3ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}input:focus,select:focus,textarea:focus{outline:none!important;border-color:#7c5cff!important;box-shadow:0 0 0 3px rgba(0,194,215,.16)!important}\na{color:#8eabff}table{border-color:var(--line)!important}th{color:#b8c7e5!important}td{border-color:var(--line)!important}\n::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:10px}\n@media(max-width:700px){.container{width:94%!important;padding-left:12px!important;padding-right:12px!important}.card,.panel{padding:16px!important}}\n</style>\n</head>\n<body>\n\n    <div class="toast-container" id="toastContainer"></div>\n\n    <header class="h-16 bg-[#12141c] border-b border-gray-800 flex items-center px-6 justify-between sticky top-0 z-10">\n        <div class="flex items-center gap-3">\n            <div class="w-10 h-10 flex items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-blue-800">\n                <i class="fas fa-cloud-upload-alt text-white"></i>\n            </div>\n            <div>\n                <h1 class="text-lg font-black">SHAPPNO <span class="text-blue-500">HOSTING</span></h1>\n                <p class="text-[10px] text-gray-400">{{ username }}</p>\n            </div>\n        </div>\n        <a href="/logout" class="text-red-500 hover:text-red-400"><i class="fas fa-sign-out-alt"></i> Logout</a>\n    </header>\n\n    <main class="container mx-auto p-4 max-w-7xl">\n        {% if current_server %}\n        \n        <div class="bg-[#12141c] rounded-xl border border-gray-800 p-3 mb-4 flex justify-between items-center flex-wrap gap-3">\n            <div class="flex flex-wrap gap-3 text-xs">\n                <span class="text-gray-400">ID: <span class="text-blue-400 font-mono">{{ current_server.server_id[:8] }}</span></span>\n                <span class="text-gray-400">CPU Limit: <span class="text-yellow-400">{{ current_server.cpu_limit | default(80) }}%</span></span>\n                <span class="text-gray-400">Expires: <span class="text-yellow-500">{{ current_server.expiry[:10] if current_server.expiry else \'N/A\' }}</span></span>\n            </div>\n            <div class="flex gap-2">\n                <button onclick="runServer()" class="bg-green-600 hover:bg-green-500 px-3 py-1.5 rounded-lg text-xs btn"><i class="fas fa-play"></i> START</button>\n                <button onclick="stopServer()" class="bg-red-600 hover:bg-red-500 px-3 py-1.5 rounded-lg text-xs btn"><i class="fas fa-stop"></i> STOP</button>\n                <button onclick="restartServer()" class="bg-yellow-600 hover:bg-yellow-500 px-3 py-1.5 rounded-lg text-xs btn"><i class="fas fa-sync-alt"></i> RESTART</button>\n                <button onclick="clearLogs()" class="bg-gray-600 hover:bg-gray-500 px-3 py-1.5 rounded-lg text-xs btn"><i class="fas fa-eraser"></i> CLEAR</button>\n            </div>\n        </div>\n\n        <div class="flex gap-6 border-b border-gray-800 mb-4">\n            <button onclick="showTab(\'console\')" id="tab-console" class="pb-2 px-1 text-sm tab-active"><i class="fas fa-terminal mr-1"></i>Console</button>\n            <button onclick="showTab(\'files\')" id="tab-files" class="pb-2 px-1 text-sm text-gray-400"><i class="fas fa-folder mr-1"></i>Files</button>\n            <button onclick="showTab(\'github\')" id="tab-github" class="pb-2 px-1 text-sm text-gray-400"><i class="fab fa-github mr-1"></i>GitHub</button>\n            <button onclick="showTab(\'startup\')" id="tab-startup" class="pb-2 px-1 text-sm text-gray-400"><i class="fas fa-rocket mr-1"></i>Startup</button>\n            <button onclick="showTab(\'profile\')" id="tab-profile" class="pb-2 px-1 text-sm text-gray-400"><i class="fas fa-user-circle mr-1"></i>My Profile</button>\n        </div>\n\n        <!-- ============ CONSOLE TAB ============ -->\n        <div id="console-tab">\n            <div class="console-box" id="logs">[INFO] Ready. Click START...</div>\n            <div class="flex gap-2 mt-3">\n                <div class="relative flex-1">\n                    <span class="absolute inset-y-0 left-3 flex items-center text-gray-500">$</span>\n                    <input type="text" id="cmdInput" onkeydown="if(event.key===\'Enter\')sendCmd()" placeholder="Type command..." \n                        class="w-full bg-[#12141c] border border-gray-700 rounded-lg p-3 pl-8 text-sm outline-none focus:border-blue-500">\n                </div>\n                <button onclick="sendCmd()" class="bg-blue-600 hover:bg-blue-500 px-5 rounded-lg text-sm btn">\n                    <i class="fas fa-paper-plane mr-1"></i>Send\n                </button>\n            </div>\n            \n            <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 mt-4">\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1"><i class="fas fa-link mr-1"></i>ADDRESS</p>\n                    <p class="text-xs text-blue-400 font-mono truncate" id="serverAddr" title="Server Address"></p>\n                </div>\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1"><i class="fas fa-microchip mr-1"></i>CPU</p>\n                    <p class="text-sm font-bold text-green-400" id="cpuDisplay">0%</p>\n                </div>\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1"><i class="fas fa-memory mr-1"></i>RAM</p>\n                    <p class="text-sm font-bold text-purple-400" id="ramDisplay">0 MB</p>\n                </div>\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1"><i class="fas fa-download mr-1"></i>NET IN</p>\n                    <p class="text-sm font-bold text-cyan-400" id="netInDisplay">0 KB</p>\n                </div>\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1"><i class="fas fa-upload mr-1"></i>NET OUT</p>\n                    <p class="text-sm font-bold text-orange-400" id="netOutDisplay">0 KB</p>\n                </div>\n                <div class="stat-card">\n                    <p class="text-[10px] text-gray-500 mb-1">STATUS</p>\n                    <p class="text-sm font-bold" id="statusDisplay">\n                        <span class="text-red-400"><span class="status-dot" style="background:#ef4444;"></span>STOPPED</span>\n                    </p>\n                </div>\n            </div>\n        </div>\n\n        <!-- ============ FILES TAB ============ -->\n        <div id="files-tab" class="hidden">\n            <div class="mb-4 flex justify-between flex-wrap gap-2 items-center">\n                <span class="text-sm text-gray-300" id="currentPathDisplay">/</span>\n                <div class="flex gap-2">\n                    <input type="file" id="fileInput" class="hidden" onchange="uploadFile()">\n                    <button onclick="document.getElementById(\'fileInput\').click()" class="bg-blue-600 hover:bg-blue-500 px-3 py-1.5 rounded-lg text-xs"><i class="fas fa-upload"></i> Upload (Max 50MB)</button>\n                    <button onclick="createFolder()" class="bg-gray-600 hover:bg-gray-500 px-3 py-1.5 rounded-lg text-xs"><i class="fas fa-folder-plus"></i> Folder</button>\n                    <button onclick="createFile()" class="bg-gray-600 hover:bg-gray-500 px-3 py-1.5 rounded-lg text-xs"><i class="fas fa-file-plus"></i> File</button>\n                </div>\n            </div>\n            <div class="bg-[#12141c] rounded-xl border border-gray-800">\n                <div id="fileList" class="divide-y divide-gray-800">\n                    <div class="p-6 text-center text-gray-500">Loading...</div>\n                </div>\n            </div>\n        </div>\n\n        <!-- ============ GITHUB TAB ============ -->\n        <div id="github-tab" class="hidden">\n            <div class="grid md:grid-cols-2 gap-4 mb-4">\n                <!-- Public Repository -->\n                <div class="github-card">\n                    <div class="flex items-center gap-2 mb-4">\n                        <div class="w-10 h-10 bg-green-500/20 rounded-lg flex items-center justify-center">\n                            <i class="fas fa-globe text-green-400 text-lg"></i>\n                        </div>\n                        <div>\n                            <h3 class="font-bold text-sm">Public Repository</h3>\n                            <p class="text-gray-500 text-[10px]">No token required</p>\n                        </div>\n                    </div>\n                    <label class="text-gray-400 text-[11px] mb-1.5 block">Repo URL</label>\n                    <input type="text" id="publicRepoUrl" placeholder="https://github.com/user/repo" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none mb-4">\n                    <button onclick="deployRepo(false)" \n                        class="w-full bg-green-600 hover:bg-green-500 py-2.5 rounded-lg text-sm font-bold transition">\n                        <i class="fas fa-download mr-2"></i>Deploy Public Repo\n                    </button>\n                </div>\n\n                <!-- Private Repository -->\n                <div class="github-card">\n                    <div class="flex items-center gap-2 mb-4">\n                        <div class="w-10 h-10 bg-yellow-500/20 rounded-lg flex items-center justify-center">\n                            <i class="fas fa-lock text-yellow-400 text-lg"></i>\n                        </div>\n                        <div>\n                            <h3 class="font-bold text-sm">Private Repository</h3>\n                            <p class="text-gray-500 text-[10px]">Access token required</p>\n                        </div>\n                    </div>\n                    <label class="text-gray-400 text-[11px] mb-1.5 block">Repo URL</label>\n                    <input type="text" id="privateRepoUrl" placeholder="https://github.com/user/repo" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none mb-3">\n                    <label class="text-gray-400 text-[11px] mb-1.5 block">Access Token</label>\n                    <input type="password" id="accessToken" placeholder="ghp_xxxxxxxxxxxx" \n                        class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none mb-4">\n                    <button onclick="deployRepo(true)" \n                        class="w-full bg-yellow-600 hover:bg-yellow-500 py-2.5 rounded-lg text-sm font-bold transition">\n                        <i class="fas fa-download mr-2"></i>Deploy Private Repo\n                    </button>\n                </div>\n            </div>\n\n            <!-- Mini Terminal (NO Send button) -->\n            <div class="bg-[#12141c] rounded-xl border border-gray-800 p-4">\n                <div class="flex justify-between items-center mb-2">\n                    <h4 class="text-xs text-gray-400 flex items-center gap-2">\n                        <i class="fas fa-terminal text-yellow-500"></i> Deployment Terminal\n                    </h4>\n                    <button onclick="clearGitLogs()" \n                        class="bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded text-[11px] transition">\n                        <i class="fas fa-eraser mr-1"></i>Clear\n                    </button>\n                </div>\n                <div class="mini-terminal" id="gitLogs">> Ready for deployment...</div>\n            </div>\n        </div>\n\n        <!-- ============ STARTUP TAB ============ -->\n        <div id="startup-tab" class="hidden">\n            <div class="bg-[#12141c] rounded-xl border border-gray-800 p-5">\n                <h3 class="text-md font-bold mb-4 text-blue-400"><i class="fas fa-cog mr-2"></i>Startup Config</h3>\n                <div class="mb-4">\n                    <label class="block text-gray-400 text-sm mb-1">Main File *</label>\n                    <input type="text" id="mainFileInput" value="{{ current_server.main_file | default(\'main.py\') }}" class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-3 py-2 text-sm text-white">\n                </div>\n                <div class="mb-4">\n                    <label class="block text-gray-400 text-sm mb-1">Requirements File</label>\n                    <input type="text" id="requirementsInput" value="{{ current_server.requirements_file | default(\'requirements.txt\') }}" class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-3 py-2 text-sm text-white">\n                </div>\n                <button onclick="saveStartup()" class="bg-blue-600 hover:bg-blue-500 px-5 py-2 rounded-lg text-sm font-bold"><i class="fas fa-save mr-1"></i> Save</button>\n            </div>\n        </div>\n\n        <!-- ============ MY PROFILE TAB (Square Card) ============ -->\n        <div id="profile-tab" class="hidden">\n            <div class="flex justify-center pt-4">\n                <div class="profile-card">\n                    <h3 class="text-md font-bold mb-1 text-blue-400"><i class="fas fa-user-circle mr-2"></i>Account Settings</h3>\n                    <p class="text-gray-500 text-xs mb-5">Update your hosting credentials</p>\n                    \n                    <div class="mb-3">\n                        <label class="block text-gray-400 text-xs mb-1.5">New Username</label>\n                        <input type="text" id="newUsername" value="{{ username }}" \n                            class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none">\n                    </div>\n                    <div class="mb-3">\n                        <label class="block text-gray-400 text-xs mb-1.5">New Password</label>\n                        <input type="password" id="newPassword" placeholder="Enter new password" \n                            class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none">\n                    </div>\n                    <div class="mb-5">\n                        <label class="block text-gray-400 text-xs mb-1.5">Confirm New Password</label>\n                        <input type="password" id="confirmPassword" placeholder="Confirm new password" \n                            class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-white focus:border-blue-500 outline-none">\n                    </div>\n                    <button onclick="updateCredentials()" \n                        class="w-full bg-blue-600 hover:bg-blue-500 py-2.5 rounded-lg text-sm font-bold transition mb-5">\n                        <i class="fas fa-check mr-1"></i> Update Credentials\n                    </button>\n\n                    <!-- System Info -->\n                    <div class="border-t border-gray-800 pt-4 mb-4">\n                        <h4 class="text-xs text-gray-400 mb-2">System Info</h4>\n                        <div class="space-y-2 text-xs">\n                            <div class="text-green-400"><span class="status-dot" style="background:#10b981;"></span> Node Status: Active</div>\n                            <div class="text-blue-400"><i class="fas fa-shield-alt mr-1"></i> Security: Encrypted</div>\n                            <div class="text-gray-400"><i class="fas fa-code-branch mr-1"></i> Version: v3.1 Stable</div>\n                        </div>\n                    </div>\n\n                    <!-- Social Support -->\n                    <div class="border-t border-gray-800 pt-4">\n                        <h4 class="text-xs text-gray-400 mb-2">Social Support</h4>\n                        <a href="https://t.me/ff_maruf" target="_blank" \n                            class="inline-flex items-center gap-2 bg-blue-600/20 hover:bg-blue-600/30 border border-blue-500/30 px-4 py-2 rounded-lg text-sm transition">\n                            <i class="fab fa-telegram-plane text-blue-400"></i>\n                            <span class="text-blue-300">Telegram Support</span>\n                        </a>\n                    </div>\n                </div>\n            </div>\n        </div>\n        \n        {% else %}\n        <div class="text-center text-gray-500 py-20"><i class="fas fa-server text-6xl mb-4 opacity-30"></i><p>No server found.</p></div>\n        {% endif %}\n    </main>\n\n    <div id="editModal" class="hidden fixed inset-0 bg-black bg-opacity-80 flex items-center justify-center p-4 z-50">\n        <div class="bg-[#12141c] w-full max-w-3xl rounded-xl border border-blue-500">\n            <div class="p-3 border-b border-gray-700 flex justify-between"><h3 id="editTitle" class="text-blue-400 text-sm"></h3><button onclick="closeEdit()" class="text-red-500 text-xl">&times;</button></div>\n            <textarea id="editor" class="w-full h-96 bg-black text-green-400 p-3 font-mono text-sm outline-none resize-none"></textarea>\n            <div class="p-3 border-t border-gray-700 text-right"><button onclick="saveFileContent()" class="bg-blue-600 px-4 py-1.5 rounded-lg text-sm"><i class="fas fa-check"></i> Save</button></div>\n        </div>\n    </div>\n\n    <script>\n        let currentServerId = \'{{ current_server.server_id }}\';\n        let editingFile = null;\n        let activeTab = \'console\';\n        let activeToast = null;\n        let currentFolder = \'\';\n        const MAX_FILE_SIZE = 50 * 1024 * 1024;\n\n        document.getElementById(\'serverAddr\').innerText = window.location.href;\n\n        document.addEventListener(\'click\', function(e) {\n            if (!e.target.closest(\'.dropdown\')) {\n                document.querySelectorAll(\'.dropdown-menu\').forEach(m => m.classList.remove(\'show\'));\n            }\n        });\n\n        function showToast(message, type=\'info\', duration=4000) {\n            const container = document.getElementById(\'toastContainer\');\n            if (activeToast && type !== \'info\') { updateToast(activeToast, message, type, duration); return; }\n            const toast = document.createElement(\'div\'); toast.className = `toast ${type}`;\n            let iconHTML = \'\';\n            if (type === \'info\') iconHTML = \'<div class="spinner"></div>\';\n            else if (type === \'success\') iconHTML = \'<i class="fas fa-check-circle text-green-400 text-lg"></i>\';\n            else if (type === \'error\') iconHTML = \'<i class="fas fa-times-circle text-red-400 text-lg"></i>\';\n            else if (type === \'warning\') iconHTML = \'<i class="fas fa-exclamation-triangle text-yellow-400 text-lg"></i>\';\n            toast.innerHTML = `<div class="flex-shrink-0">${iconHTML}</div><div class="flex-1"><p class="text-sm">${message}</p></div><button onclick="this.parentElement.remove();activeToast=null;" class="text-gray-500 hover:text-gray-300"><i class="fas fa-times text-xs"></i></button>`;\n            container.appendChild(toast);\n            if (type === \'info\') activeToast = toast;\n            if (duration > 0 && type !== \'info\') {\n                setTimeout(() => { toast.style.animation = \'slideOut 0.3s ease-out forwards\'; setTimeout(() => { toast.remove(); if(activeToast===toast) activeToast=null; }, 300); }, duration);\n            }\n        }\n\n        function updateToast(toast, message, type, duration) {\n            const iconDiv = toast.querySelector(\'.flex-shrink-0\'); const msgP = toast.querySelector(\'.text-sm\');\n            if (iconDiv) {\n                if (type === \'success\') iconDiv.innerHTML = \'<i class="fas fa-check-circle text-green-400 text-lg"></i>\';\n                else if (type === \'error\') iconDiv.innerHTML = \'<i class="fas fa-times-circle text-red-400 text-lg"></i>\';\n                else if (type === \'warning\') iconDiv.innerHTML = \'<i class="fas fa-exclamation-triangle text-yellow-400 text-lg"></i>\';\n            }\n            if (msgP) msgP.textContent = message;\n            toast.className = `toast ${type}`; activeToast = null;\n            if (duration > 0) { setTimeout(() => { toast.style.animation = \'slideOut 0.3s ease-out forwards\'; setTimeout(() => toast.remove(), 300); }, duration); }\n        }\n\n        function toggleDropdown(event, fileId) {\n            event.stopPropagation();\n            document.querySelectorAll(\'.dropdown-menu\').forEach(m => { if (m.id !== \'dropdown-\' + fileId) m.classList.remove(\'show\'); });\n            document.getElementById(\'dropdown-\' + fileId).classList.toggle(\'show\');\n        }\n\n        function showTab(tab) {\n            activeTab = tab;\n            [\'console\',\'files\',\'github\',\'startup\',\'profile\'].forEach(t => {\n                const el = document.getElementById(`${t}-tab`);\n                const btn = document.getElementById(`tab-${t}`);\n                if(el) el.classList.toggle(\'hidden\', t!==tab);\n                if(btn) btn.className = t===tab ? \'pb-2 px-1 text-sm tab-active\' : \'pb-2 px-1 text-sm text-gray-400\';\n            });\n            if(tab===\'files\') loadFileList(currentFolder);\n            if(tab===\'github\') loadGitLogs();\n            if(tab===\'startup\') loadStartup();\n        }\n\n        function runServer() {\n            showToast(\'Starting server...\', \'info\', 0);\n            fetch(`/api/run/${currentServerId}`, {method:\'POST\'}).then(r=>r.json()).then(data => {\n                if(data.status===\'success\') { showToast(\'Server started!\', \'success\', 3000); setTimeout(()=>location.reload(),1500); }\n                else showToast(data.msg, \'error\', 4000);\n            }).catch(() => showToast(\'Connection failed!\', \'error\', 4000));\n        }\n\n        function stopServer() {\n            showToast(\'Stopping server...\', \'info\', 0);\n            fetch(`/api/stop/${currentServerId}`, {method:\'POST\'}).then(r=>r.json()).then(data => {\n                if(data.status===\'success\') { showToast(\'Server stopped!\', \'warning\', 3000); setTimeout(()=>location.reload(),1500); }\n                else showToast(data.msg, \'error\', 4000);\n            }).catch(() => showToast(\'Connection failed!\', \'error\', 4000));\n        }\n\n        function restartServer() {\n            showToast(\'Restarting...\', \'info\', 0);\n            fetch(`/api/stop/${currentServerId}`, {method:\'POST\'}).then(() => {\n                setTimeout(() => {\n                    fetch(`/api/run/${currentServerId}`, {method:\'POST\'}).then(r=>r.json()).then(data => {\n                        if(data.status===\'success\') { showToast(\'Restarted!\', \'success\', 3000); setTimeout(()=>location.reload(),1500); }\n                        else showToast(data.msg, \'error\', 4000);\n                    });\n                }, 2000);\n            });\n        }\n\n        function clearLogs() {\n            fetch(`/api/clear_logs/${currentServerId}`, {method:\'POST\'}).then(r=>r.json()).then(data => {\n                if(data.status===\'success\') { document.getElementById(\'logs\').innerHTML = \'[INFO] Cleared.\'; showToast(\'Logs cleared!\', \'success\', 2000); }\n                else showToast(data.msg, \'error\', 3000);\n            }).catch(() => showToast(\'Failed!\', \'error\', 3000));\n        }\n\n        function sendCmd() {\n            let inp = document.getElementById(\'cmdInput\'); let val = inp.value.trim(); if(!val) return;\n            let d = new Date().toLocaleTimeString(\'en-US\',{hour12:false});\n            document.getElementById(\'logs\').innerHTML += `\\n<span style="color:#fa0">[${d}] $ ${val}</span>`;\n            fetch(\'/api/command\', {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({cmd:val, server_id:currentServerId})}).then(()=>{inp.value=\'\';});\n        }\n\n        function updateStats() {\n            fetch(`/api/stats/${currentServerId}`).then(r=>r.json()).then(data => {\n                document.getElementById(\'cpuDisplay\').innerText = data.cpu || \'0%\';\n                document.getElementById(\'ramDisplay\').innerText = data.ram || \'0 MB\';\n                document.getElementById(\'netInDisplay\').innerText = data.net_in || \'0 KB\';\n                document.getElementById(\'netOutDisplay\').innerText = data.net_out || \'0 KB\';\n                const status = (data.status||\'stopped\').toUpperCase();\n                const isRunning = status === \'RUNNING\';\n                const color = isRunning ? \'#10b981\' : \'#ef4444\';\n                const textColor = isRunning ? \'text-green-400\' : \'text-red-400\';\n                document.getElementById(\'statusDisplay\').innerHTML = `<span class="${textColor}"><span class="status-dot" style="background:${color};"></span>${status}</span>`;\n            });\n        }\n\n        function loadLogs() {\n            fetch(`/api/logs/${currentServerId}`).then(r=>r.json()).then(data => {\n                const d = document.getElementById(\'logs\');\n                if(d) { d.innerHTML = data.logs || \'[INFO] No logs yet...\'; d.scrollTop = d.scrollHeight; }\n            });\n        }\n\n        function updateBreadcrumb() {\n            const display = document.getElementById(\'currentPathDisplay\');\n            if (!currentFolder) {\n                display.innerHTML = \'<i class="fas fa-folder-open mr-1 text-yellow-500"></i> /\';\n            } else {\n                const parts = currentFolder.split(\'/\').filter(p => p);\n                let html = \'<i class="fas fa-folder-open mr-1 text-yellow-500"></i> \';\n                html += \'<a onclick="navigateTo(\\\'\\\')" class="cursor-pointer text-blue-400 hover:underline">/</a>\';\n                let path = \'\';\n                parts.forEach((part, i) => {\n                    path += \'/\' + part;\n                    if (i === parts.length - 1) {\n                        html += `<span class="text-gray-400">${part}</span>`;\n                    } else {\n                        html += `<a onclick="navigateTo(\'${path}\')" class="cursor-pointer text-blue-400 hover:underline">/${part}</a>`;\n                    }\n                });\n                display.innerHTML = html;\n            }\n        }\n\n        function navigateTo(folder) {\n            currentFolder = folder;\n            loadFileList(folder);\n        }\n\n        function loadFileList(folder = \'\') {\n            currentFolder = folder;\n            updateBreadcrumb();\n            \n            let url = `/api/files/${currentServerId}`;\n            if (folder) url += `?folder=${encodeURIComponent(folder)}`;\n            \n            fetch(url).then(r=>r.json()).then(data => {\n                if(!data.files||data.files.length===0) { \n                    document.getElementById(\'fileList\').innerHTML=`<div class="p-6 text-center text-gray-500"><i class="fas fa-folder-open mr-2"></i>Empty folder</div>`; \n                    return; \n                }\n                let h = \'<table class="w-full text-sm"><tbody>\';\n                \n                if (folder) {\n                    const parentFolder = folder.split(\'/\').slice(0, -1).join(\'/\');\n                    h += `<tr class="border-b border-gray-800 hover:bg-[#1a1d27] cursor-pointer" onclick="navigateTo(\'${parentFolder}\')">\n                        <td class="p-3" colspan="4"><i class="fas fa-arrow-left text-gray-400 mr-2"></i><span class="text-gray-400">.. (Go Back)</span></td>\n                    </tr>`;\n                }\n                \n                data.files.forEach((f, index) => {\n                    const fileId = \'file-\' + index;\n                    \n                    if (f.is_dir) {\n                        const folderPath = folder ? folder + \'/\' + f.name : f.name;\n                        h += `<tr class="border-b border-gray-800 hover:bg-[#1a1d27] cursor-pointer" onclick="navigateTo(\'${folderPath}\')">\n                            <td class="p-3"><i class="fas fa-folder text-yellow-500 mr-2"></i><span class="text-yellow-400">${f.name}</span></td>\n                            <td class="p-3 text-gray-400 text-xs">-</td>\n                            <td class="p-3 text-gray-500 text-xs">${f.modified}</td>\n                            <td class="p-3 text-right">\n                                <div class="dropdown" onclick="event.stopPropagation()">\n                                    <button onclick="toggleDropdown(event, \'${fileId}\')" class="text-gray-400 hover:text-white px-2 py-1 rounded"><i class="fas fa-ellipsis-v"></i></button>\n                                    <div class="dropdown-menu" id="dropdown-${fileId}">\n                                        <button onclick="renameFilePrompt(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-i-cursor text-yellow-400"></i> Rename</button>\n                                        <button onclick="deleteFile(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-trash text-red-400"></i> Delete</button>\n                                    </div>\n                                </div>\n                            </td>\n                        </tr>`;\n                    } else {\n                        let icon = f.name.endsWith(\'.zip\') ? \'<i class="fas fa-file-archive text-orange-400 mr-2"></i>\' : \'<i class="fas fa-file-code text-blue-400 mr-2"></i>\';\n                        let size = (f.size/1024).toFixed(1) + \' KB\';\n                        if (f.size > 1024*1024) size = (f.size/(1024*1024)).toFixed(1) + \' MB\';\n                        \n                        let menuItems = \'\';\n                        if (f.name.endsWith(\'.zip\')) {\n                            menuItems += `<button onclick="unzipFile(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-file-archive text-green-400"></i> Extract</button>`;\n                            menuItems += `<button onclick="renameFilePrompt(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-i-cursor text-yellow-400"></i> Rename</button>`;\n                            menuItems += `<button onclick="deleteFile(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-trash text-red-400"></i> Delete</button>`;\n                        } else {\n                            menuItems += `<button onclick="editFile(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-edit text-blue-400"></i> Edit</button>`;\n                            menuItems += `<button onclick="renameFilePrompt(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-i-cursor text-yellow-400"></i> Rename</button>`;\n                            menuItems += `<button onclick="deleteFile(\'${f.name}\');document.querySelectorAll(\'.dropdown-menu\').forEach(m=>m.classList.remove(\'show\'));"><i class="fas fa-trash text-red-400"></i> Delete</button>`;\n                        }\n                        \n                        h += `<tr class="border-b border-gray-800 hover:bg-[#1a1d27]">\n                            <td class="p-3">${icon}${f.name}</td>\n                            <td class="p-3 text-gray-400 text-xs">${size}</td>\n                            <td class="p-3 text-gray-500 text-xs">${f.modified}</td>\n                            <td class="p-3 text-right">\n                                <div class="dropdown">\n                                    <button onclick="toggleDropdown(event, \'${fileId}\')" class="text-gray-400 hover:text-white px-2 py-1 rounded"><i class="fas fa-ellipsis-v"></i></button>\n                                    <div class="dropdown-menu" id="dropdown-${fileId}">${menuItems}</div>\n                                </div>\n                            </td>\n                        </tr>`;\n                    }\n                });\n                h += \'</tbody></table>\';\n                document.getElementById(\'fileList\').innerHTML = h;\n            });\n        }\n\n        function uploadFile() {\n            let f = document.getElementById(\'fileInput\').files[0];\n            if(!f) return;\n            \n            if (f.size > MAX_FILE_SIZE) {\n                showToast(`File too large! Max ${MAX_FILE_SIZE/(1024*1024)}MB allowed`, \'error\', 4000);\n                document.getElementById(\'fileInput\').value = \'\';\n                return;\n            }\n            \n            let fd = new FormData(); fd.append(\'file\', f);\n            if (currentFolder) fd.append(\'folder\', currentFolder);\n            \n            showToast(\'Uploading...\', \'info\', 0);\n            fetch(`/api/upload/${currentServerId}`, {method:\'POST\', body:fd}).then(() => {\n                loadFileList(currentFolder); document.getElementById(\'fileInput\').value=\'\';\n                showToast(\'Uploaded!\', \'success\', 2000);\n            });\n        }\n\n        function createFolder() { \n            const n = prompt(\'Folder name:\'); \n            if(n) {\n                const folderPath = currentFolder ? currentFolder + \'/\' + n : n;\n                fetch(`/api/create_folder/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({foldername: folderPath})}).then(()=>loadFileList(currentFolder)); \n            }\n        }\n        \n        function createFile() { \n            const n = prompt(\'File name:\',\'newfile.py\'); \n            if(n) {\n                const filePath = currentFolder ? currentFolder + \'/\' + n : n;\n                fetch(`/api/file/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({filename: filePath, content:\'# New file\'})}).then(()=>loadFileList(currentFolder)); \n            }\n        }\n        \n        function unzipFile(filename) {\n            const filePath = currentFolder ? currentFolder + \'/\' + filename : filename;\n            showToast(\'Extracting...\', \'info\', 0);\n            fetch(`/api/unzip/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({filename: filePath})})\n            .then(r=>r.json()).then(data => {\n                if(data.status === \'success\') { showToast(\'Extracted!\', \'success\', 3000); loadFileList(currentFolder); }\n                else showToast(data.msg || \'Failed!\', \'error\', 3000);\n            });\n        }\n        \n        function renameFilePrompt(oldName) {\n            const newName = prompt(\'Enter new name:\', oldName);\n            if(newName && newName !== oldName) {\n                const oldPath = currentFolder ? currentFolder + \'/\' + oldName : oldName;\n                const newPath = currentFolder ? currentFolder + \'/\' + newName : newName;\n                fetch(`/api/rename/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({old_name: oldPath, new_name: newPath})}).then(r=>r.json()).then(data => {\n                    if(data.success) { showToast(\'Renamed!\', \'success\', 2000); loadFileList(currentFolder); }\n                    else showToast(data.error || \'Failed!\', \'error\', 3000);\n                });\n            }\n        }\n        \n        function editFile(filename) {\n            editingFile = currentFolder ? currentFolder + \'/\' + filename : filename;\n            fetch(`/api/file/${currentServerId}?filename=${encodeURIComponent(editingFile)}`).then(r=>r.json()).then(data => {\n                document.getElementById(\'editor\').value = data.content || \'\';\n                document.getElementById(\'editTitle\').innerHTML = `<i class="fas fa-edit mr-2"></i>${editingFile}`;\n                document.getElementById(\'editModal\').classList.remove(\'hidden\');\n            });\n        }\n        \n        function saveFileContent() {\n            fetch(`/api/file/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({filename:editingFile, content:document.getElementById(\'editor\').value})}).then(()=>{closeEdit();loadFileList(currentFolder);showToast(\'Saved!\',\'success\',2000);});\n        }\n        \n        function deleteFile(filename) {\n            const filePath = currentFolder ? currentFolder + \'/\' + filename : filename;\n            if(confirm(`Delete "${filename}"?`)) {\n                fetch(`/api/file/${currentServerId}`, {method:\'DELETE\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({filename: filePath})}).then(()=>loadFileList(currentFolder));\n            }\n        }\n        \n        function closeEdit() { document.getElementById(\'editModal\').classList.add(\'hidden\'); editingFile=null; }\n        \n        function loadStartup() {\n            fetch(`/api/get_startup/${currentServerId}`).then(r=>r.json()).then(data => {\n                document.getElementById(\'mainFileInput\').value = data.main_file||\'main.py\';\n                document.getElementById(\'requirementsInput\').value = data.requirements_file||\'\';\n            });\n        }\n        \n        function saveStartup() {\n            fetch(`/api/set_startup/${currentServerId}`, {method:\'POST\', headers:{\'Content-Type\':\'application/json\'}, body:JSON.stringify({main_file:document.getElementById(\'mainFileInput\').value.trim(), requirements_file:document.getElementById(\'requirementsInput\').value.trim()||null})}).then(()=>showToast(\'Saved!\',\'success\',2000));\n        }\n\n        // ============ GITHUB ============\n        function deployRepo(isPrivate) {\n            const repoUrl = isPrivate ? document.getElementById(\'privateRepoUrl\').value.trim() : document.getElementById(\'publicRepoUrl\').value.trim();\n            const accessToken = isPrivate ? document.getElementById(\'accessToken\').value.trim() : \'\';\n            \n            if (!repoUrl) {\n                showToast(\'Repository URL is required!\', \'error\');\n                return;\n            }\n            \n            if (isPrivate && !accessToken) {\n                showToast(\'Access token is required for private repos!\', \'error\');\n                return;\n            }\n            \n            showToast(\'Starting deployment...\', \'info\', 0);\n            \n            fetch(`/api/github/deploy/${currentServerId}`, {\n                method: \'POST\',\n                headers: {\'Content-Type\': \'application/json\'},\n                body: JSON.stringify({\n                    repo_url: repoUrl,\n                    access_token: accessToken,\n                    is_private: isPrivate\n                })\n            })\n            .then(r => r.json())\n            .then(d => {\n                if (d.status === \'success\') {\n                    showToast(\'Deployment started! Check terminal.\', \'success\');\n                    loadGitLogs();\n                    setTimeout(() => {\n                        if (activeTab === \'files\') loadFileList(currentFolder);\n                    }, 5000);\n                } else {\n                    showToast(d.msg || \'Deployment failed!\', \'error\');\n                }\n            })\n            .catch(() => showToast(\'Connection failed!\', \'error\'));\n        }\n        \n        function loadGitLogs() {\n            fetch(`/api/github/logs/${currentServerId}`)\n                .then(r => r.json())\n                .then(d => {\n                    const el = document.getElementById(\'gitLogs\');\n                    if (el) {\n                        el.innerHTML = d.logs || \'> Ready for deployment...\';\n                        el.scrollTop = el.scrollHeight;\n                    }\n                });\n        }\n        \n        function clearGitLogs() {\n            fetch(`/api/github/clear_logs/${currentServerId}`, {method: \'POST\'})\n                .then(() => {\n                    document.getElementById(\'gitLogs\').innerHTML = \'> Terminal cleared. Ready for deployment...\';\n                    showToast(\'Terminal cleared!\', \'success\', 2000);\n                });\n        }\n\n        // ============ PROFILE ============\n        function updateCredentials() {\n            const newPass = document.getElementById(\'newPassword\').value;\n            const confirm = document.getElementById(\'confirmPassword\').value;\n            \n            if (!newPass || !confirm) {\n                showToast(\'Please fill all password fields!\', \'error\');\n                return;\n            }\n            if (newPass !== confirm) {\n                showToast(\'Passwords do not match!\', \'error\');\n                return;\n            }\n            if (newPass.length < 4) {\n                showToast(\'Password must be at least 4 characters!\', \'error\');\n                return;\n            }\n            \n            showToast(\'Updating credentials...\', \'info\', 0);\n            \n            fetch(`/api/change_password/${currentServerId}`, {\n                method: \'POST\',\n                headers: {\'Content-Type\': \'application/json\'},\n                body: JSON.stringify({\n                    current_password: \'\',\n                    new_password: newPass\n                })\n            })\n            .then(r => r.json())\n            .then(d => {\n                if (d.success || d.msg) {\n                    showToast(\'Password updated successfully!\', \'success\');\n                    document.getElementById(\'newPassword\').value = \'\';\n                    document.getElementById(\'confirmPassword\').value = \'\';\n                } else {\n                    showToast(d.error || \'Update failed!\', \'error\');\n                }\n            })\n            .catch(() => showToast(\'Connection failed!\', \'error\'));\n        }\n\n        loadLogs(); updateStats();\n        setInterval(() => { if(activeTab===\'console\') loadLogs(); updateStats(); if(activeTab===\'github\') loadGitLogs(); }, 3000);\n    </script>\n</body>\n</html>', 'landing.html': '<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>SHAPPNO HOSTING - Free Python Bot Hosting</title>\n    <script src="https://cdn.tailwindcss.com"></script>\n    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">\n    <style>\n        @import url(\'https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&display=swap\');\n        \n        * { font-family: \'Poppins\', sans-serif; }\n        \n        body { background: #0a0c14; color: #fff; overflow-x: hidden; }\n        \n        .gradient-text {\n            background: linear-gradient(135deg, #3b82f6, #8b5cf6);\n            -webkit-background-clip: text;\n            -webkit-text-fill-color: transparent;\n        }\n        \n        .hero-glow {\n            background: radial-gradient(circle at center, rgba(59,130,246,0.15) 0%, transparent 70%);\n        }\n        \n        .card {\n            background: rgba(18,20,28,0.8);\n            border: 1px solid rgba(59,130,246,0.2);\n            border-radius: 16px;\n            transition: all 0.3s ease;\n        }\n        .card:hover {\n            border-color: rgba(59,130,246,0.5);\n            transform: translateY(-2px);\n            box-shadow: 0 20px 40px rgba(59,130,246,0.1);\n        }\n        \n        .btn-blue {\n            background: linear-gradient(135deg, #3b82f6, #2563eb);\n            border: none;\n            padding: 12px 28px;\n            border-radius: 10px;\n            font-weight: 600;\n            transition: all 0.3s ease;\n            display: inline-flex;\n            align-items: center;\n            gap: 8px;\n            cursor: pointer;\n            text-decoration: none;\n            color: white;\n        }\n        .btn-blue:hover {\n            transform: translateY(-2px);\n            box-shadow: 0 10px 30px rgba(59,130,246,0.3);\n        }\n        \n        .btn-dark {\n            background: #1a1d27;\n            border: 2px solid #2a2d37;\n            padding: 12px 28px;\n            border-radius: 10px;\n            font-weight: 600;\n            transition: all 0.3s ease;\n            display: inline-flex;\n            align-items: center;\n            gap: 8px;\n            cursor: pointer;\n            text-decoration: none;\n            color: white;\n        }\n        .btn-dark:hover {\n            background: #252836;\n            border-color: #3b82f6;\n        }\n        \n        .stat-number {\n            font-size: 2rem;\n            font-weight: 800;\n            background: linear-gradient(135deg, #3b82f6, #60a5fa);\n            -webkit-background-clip: text;\n            -webkit-text-fill-color: transparent;\n        }\n        @media (min-width: 768px) {\n            .stat-number { font-size: 2.5rem; }\n        }\n        \n        .feature-icon {\n            width: 45px;\n            height: 45px;\n            border-radius: 12px;\n            display: flex;\n            align-items: center;\n            justify-content: center;\n            font-size: 20px;\n        }\n        @media (min-width: 768px) {\n            .feature-icon { width: 50px; height: 50px; font-size: 22px; }\n        }\n        \n        .pricing-card {\n            border: 1px solid rgba(59,130,246,0.3);\n            background: rgba(18,20,28,0.9);\n            border-radius: 20px;\n        }\n        .pricing-card.popular {\n            border-color: #3b82f6;\n            background: rgba(59,130,246,0.08);\n            position: relative;\n        }\n        .popular-badge {\n            position: absolute;\n            top: -14px;\n            left: 50%;\n            transform: translateX(-50%);\n            background: #3b82f6;\n            color: white;\n            padding: 5px 20px;\n            border-radius: 20px;\n            font-size: 11px;\n            font-weight: 600;\n            white-space: nowrap;\n        }\n        \n        @keyframes float {\n            0%, 100% { transform: translateY(0); }\n            50% { transform: translateY(-8px); }\n        }\n        .float { animation: float 3s ease-in-out infinite; }\n        \n        /* Smooth scroll */\n        html { scroll-behavior: smooth; }\n    </style>\n\n<style id="modern-hosting-ui">\n:root{--bg:#080d1b;--surface:#111a2e;--surface2:#17233b;--line:rgba(148,163,184,.18);--text:#eaf0ff;--muted:#9aa9c4;--accent:#00c2d7;--accent2:#8b5cf6;--radius:18px}\nhtml{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 12% 0%,rgba(0,194,215,.16),transparent 38%),radial-gradient(ellipse at 90% 10%,rgba(139,92,246,.12),transparent 32%),#080d1b!important;color:var(--text)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,\'Segoe UI\',sans-serif!important}\n.container,.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container{border-radius:var(--radius)!important}\n.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container,[class*=card]{background:linear-gradient(145deg,rgba(23,35,59,.96),rgba(15,24,42,.96))!important;border:1px solid var(--line)!important;box-shadow:0 18px 48px rgba(0,0,0,.24)!important}\nbutton,.btn,a.btn,input[type=submit]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}\nbutton:hover,.btn:hover,input[type=submit]:hover{transform:translateY(-2px);filter:brightness(1.09);box-shadow:0 8px 24px rgba(124,92,255,.22)}\nbutton,.btn-primary,input[type=submit],.primary-btn{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}\ninput,select,textarea{background:#0b1426!important;color:#edf3ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}input:focus,select:focus,textarea:focus{outline:none!important;border-color:#7c5cff!important;box-shadow:0 0 0 3px rgba(0,194,215,.16)!important}\na{color:#8eabff}table{border-color:var(--line)!important}th{color:#b8c7e5!important}td{border-color:var(--line)!important}\n::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:10px}\n@media(max-width:700px){.container{width:94%!important;padding-left:12px!important;padding-right:12px!important}.card,.panel{padding:16px!important}}\n</style>\n</head>\n<body>\n    \n    <!-- Navbar -->\n    <nav class="fixed top-0 w-full z-50 bg-[#0a0c14]/90 backdrop-blur-md border-b border-gray-800">\n        <div class="container mx-auto px-4 md:px-6 py-3 md:py-4 flex justify-between items-center">\n            <div class="flex items-center gap-2 md:gap-3">\n                <div class="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-blue-600 to-blue-400 rounded-lg md:rounded-xl flex items-center justify-center">\n                    <i class="fas fa-cloud-upload-alt text-white text-sm md:text-base"></i>\n                </div>\n                <span class="text-lg md:text-xl font-bold">SHAPPNO <span class="text-blue-400">HOSTING</span></span>\n            </div>\n            <div class="hidden lg:flex gap-6 text-sm">\n                <a href="#features" class="text-gray-400 hover:text-white transition">Features</a>\n                <a href="#pricing" class="text-gray-400 hover:text-white transition">Pricing</a>\n                <a href="#how" class="text-gray-400 hover:text-white transition">How It Works</a>\n                <a href="#faq" class="text-gray-400 hover:text-white transition">FAQ</a>\n            </div>\n            <a href="https://t.me/SHAPPNO_FREE_HOSTING_BOT" target="_blank" class="btn-blue text-xs md:text-sm !py-2 !px-4 md:!py-3 md:!px-6">\n                <i class="fab fa-telegram-plane"></i> <span class="hidden sm:inline">Get Started Free</span>\n            </a>\n        </div>\n    </nav>\n\n    <!-- Hero Section -->\n    <section class="pt-24 md:pt-32 pb-16 md:pb-20 px-4 md:px-6 hero-glow">\n        <div class="container mx-auto text-center max-w-4xl">\n            <div class="inline-block bg-blue-500/10 border border-blue-500/30 rounded-full px-3 md:px-4 py-1 md:py-1.5 text-xs text-blue-400 mb-4 md:mb-6">\n                🚀 Free Python Bot Hosting Platform\n            </div>\n            <h1 class="text-3xl md:text-5xl lg:text-6xl font-extrabold mb-4 md:mb-6 leading-tight">\n                Host Your <span class="gradient-text">Python Bots</span><br>For Free Forever!\n            </h1>\n            <p class="text-gray-400 text-sm md:text-lg lg:text-xl mb-8 md:mb-10 max-w-2xl mx-auto px-2">\n                The easiest way to host your Telegram/Discord bots. Get a free panel with 5 referrals or use a redeem code. 24/7 uptime, instant setup!\n            </p>\n            <div class="flex flex-col sm:flex-row gap-3 md:gap-4 justify-center items-center">\n                <a href="https://t.me/SHAPPNO_FREE_HOSTING_BOT" target="_blank" class="btn-blue text-sm md:text-base w-full sm:w-auto justify-center">\n                    <i class="fab fa-telegram-plane"></i> Get Started Free\n                </a>\n                <a href="https://t.me/ff_maruf" target="_blank" class="btn-dark text-sm md:text-base w-full sm:w-auto justify-center">\n                    <i class="fab fa-telegram"></i> Contact Developer\n                </a>\n            </div>\n            \n            <!-- Stats -->\n            <div class="grid grid-cols-3 gap-4 md:gap-6 mt-12 md:mt-16 max-w-lg mx-auto">\n                <div>\n                    <div class="stat-number">500+</div>\n                    <div class="text-gray-500 text-[10px] md:text-xs">Active Panels</div>\n                </div>\n                <div>\n                    <div class="stat-number">24/7</div>\n                    <div class="text-gray-500 text-[10px] md:text-xs">Uptime</div>\n                </div>\n                <div>\n                    <div class="stat-number">Free</div>\n                    <div class="text-gray-500 text-[10px] md:text-xs">Forever</div>\n                </div>\n            </div>\n        </div>\n    </section>\n\n    <!-- Features -->\n    <section id="features" class="py-16 md:py-20 px-4 md:px-6">\n        <div class="container mx-auto max-w-6xl">\n            <div class="text-center mb-12 md:mb-16">\n                <h2 class="text-2xl md:text-4xl font-bold mb-3 md:mb-4">Why Choose <span class="gradient-text">SHAPPNO HOSTING</span>?</h2>\n                <p class="text-gray-400 text-sm md:text-base">Everything you need to host your Python bots</p>\n            </div>\n            \n            <div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6">\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-blue-500/20 text-blue-400 mb-3 md:mb-4"><i class="fas fa-bolt"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Instant Setup</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Create your panel in seconds. No complex configuration needed.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-green-500/20 text-green-400 mb-3 md:mb-4"><i class="fas fa-shield-halved"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">24/7 Uptime</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Your bots run around the clock with automatic crash recovery.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-purple-500/20 text-purple-400 mb-3 md:mb-4"><i class="fas fa-gift"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Referral Rewards</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Get a FREE panel for every 5 referrals. Unlimited rewards!</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-yellow-500/20 text-yellow-400 mb-3 md:mb-4"><i class="fas fa-file-code"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">File Manager</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Upload, edit, rename files directly from browser with ZIP support.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-red-500/20 text-red-400 mb-3 md:mb-4"><i class="fas fa-terminal"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Web Console</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Real-time log viewer. See your bot output instantly.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <div class="feature-icon bg-cyan-500/20 text-cyan-400 mb-3 md:mb-4"><i class="fas fa-gauge"></i></div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Resource Monitor</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Track CPU, RAM, and Network usage in real-time.</p>\n                </div>\n            </div>\n        </div>\n    </section>\n\n    <!-- How It Works -->\n    <section id="how" class="py-16 md:py-20 px-4 md:px-6 bg-[#0e1018]">\n        <div class="container mx-auto max-w-4xl text-center">\n            <h2 class="text-2xl md:text-4xl font-bold mb-12 md:mb-16">How It <span class="gradient-text">Works</span></h2>\n            <div class="grid grid-cols-1 sm:grid-cols-3 gap-6 md:gap-8">\n                <div>\n                    <div class="w-14 h-14 md:w-16 md:h-16 bg-blue-600 rounded-2xl flex items-center justify-center text-xl md:text-2xl font-bold mx-auto mb-3 md:mb-4">1</div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Join Telegram Bot</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Start our Telegram bot and verify your account.</p>\n                </div>\n                <div>\n                    <div class="w-14 h-14 md:w-16 md:h-16 bg-blue-600 rounded-2xl flex items-center justify-center text-xl md:text-2xl font-bold mx-auto mb-3 md:mb-4">2</div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Share Referral Link</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Get 5 people to join using your referral link.</p>\n                </div>\n                <div>\n                    <div class="w-14 h-14 md:w-16 md:h-16 bg-blue-600 rounded-2xl flex items-center justify-center text-xl md:text-2xl font-bold mx-auto mb-3 md:mb-4">3</div>\n                    <h3 class="font-bold text-base md:text-lg mb-1 md:mb-2">Claim Free Panel!</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Create your panel and start hosting instantly!</p>\n                </div>\n            </div>\n        </div>\n    </section>\n\n    <!-- Pricing -->\n    <section id="pricing" class="py-16 md:py-20 px-4 md:px-6">\n        <div class="container mx-auto max-w-5xl">\n            <div class="text-center mb-12 md:mb-16">\n                <h2 class="text-2xl md:text-4xl font-bold mb-3 md:mb-4">Simple <span class="gradient-text">Pricing</span></h2>\n                <p class="text-gray-400 text-sm md:text-base">Get started for free, upgrade when needed</p>\n            </div>\n            \n            <div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6">\n                <!-- Free -->\n                <div class="pricing-card p-6 md:p-8 text-center">\n                    <div class="text-3xl md:text-4xl mb-3 md:mb-4">🆓</div>\n                    <h3 class="font-bold text-lg md:text-xl mb-1 md:mb-2">Free</h3>\n                    <p class="text-gray-400 text-xs md:text-sm mb-4 md:mb-6">Via Referrals</p>\n                    <div class="text-3xl md:text-4xl font-extrabold mb-4 md:mb-6">$0</div>\n                    <ul class="text-xs md:text-sm text-gray-400 space-y-2 md:space-y-3 mb-6 md:mb-8 text-left">\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 5 Referrals Required</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 3 Days Validity</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 1GB RAM / 1GB Disk</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 30% CPU Limit</li>\n                    </ul>\n                    <a href="https://t.me/SHAPPNO_FREE_HOSTING_BOT" target="_blank" class="btn-dark w-full justify-center text-sm md:text-base">Get Free</a>\n                </div>\n                \n                <!-- Popular -->\n                <div class="pricing-card popular p-6 md:p-8 text-center">\n                    <div class="popular-badge">🔥 Most Popular</div>\n                    <div class="text-3xl md:text-4xl mb-3 md:mb-4">⭐</div>\n                    <h3 class="font-bold text-lg md:text-xl mb-1 md:mb-2">Standard</h3>\n                    <p class="text-gray-400 text-xs md:text-sm mb-4 md:mb-6">7 Days Panel</p>\n                    <div class="text-3xl md:text-4xl font-extrabold mb-4 md:mb-6">$2</div>\n                    <ul class="text-xs md:text-sm text-gray-400 space-y-2 md:space-y-3 mb-6 md:mb-8 text-left">\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> No Referrals Needed</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 7 Days Validity</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 1GB RAM / 1GB Disk</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 50% CPU Limit</li>\n                    </ul>\n                    <a href="https://t.me/ff_maruf" target="_blank" class="btn-blue w-full justify-center text-sm md:text-base">Buy Now</a>\n                </div>\n                \n                <!-- Premium -->\n                <div class="pricing-card p-6 md:p-8 text-center sm:col-span-2 lg:col-span-1">\n                    <div class="text-3xl md:text-4xl mb-3 md:mb-4">💎</div>\n                    <h3 class="font-bold text-lg md:text-xl mb-1 md:mb-2">Premium</h3>\n                    <p class="text-gray-400 text-xs md:text-sm mb-4 md:mb-6">30 Days Panel</p>\n                    <div class="text-3xl md:text-4xl font-extrabold mb-4 md:mb-6">$5</div>\n                    <ul class="text-xs md:text-sm text-gray-400 space-y-2 md:space-y-3 mb-6 md:mb-8 text-left">\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> No Referrals Needed</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 30 Days Validity</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 2GB RAM / 2GB Disk</li>\n                        <li><i class="fas fa-check text-green-400 mr-2"></i> 80% CPU Limit</li>\n                    </ul>\n                    <a href="https://t.me/ff_maruf" target="_blank" class="btn-blue w-full justify-center text-sm md:text-base">Buy Now</a>\n                </div>\n            </div>\n        </div>\n    </section>\n\n    <!-- FAQ -->\n    <section id="faq" class="py-16 md:py-20 px-4 md:px-6 bg-[#0e1018]">\n        <div class="container mx-auto max-w-3xl">\n            <div class="text-center mb-12 md:mb-16">\n                <h2 class="text-2xl md:text-4xl font-bold mb-3 md:mb-4">Frequently <span class="gradient-text">Asked Questions</span></h2>\n            </div>\n            <div class="space-y-3 md:space-y-4">\n                <div class="card p-4 md:p-6">\n                    <h3 class="font-bold text-sm md:text-base mb-1 md:mb-2">🤔 How do I get a free panel?</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Share your referral link with 5 friends. When they join our Telegram bot using your link, you get a free panel!</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <h3 class="font-bold text-sm md:text-base mb-1 md:mb-2">⚡ How fast is the setup?</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Instant! As soon as you create a panel, it\'s ready to use. Just upload your bot file and click Start.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <h3 class="font-bold text-sm md:text-base mb-1 md:mb-2">🔄 What happens after expiry?</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Your panel expires. But you can get another one by referring 5 more people! Or buy a longer plan.</p>\n                </div>\n                <div class="card p-4 md:p-6">\n                    <h3 class="font-bold text-sm md:text-base mb-1 md:mb-2">🐍 What Python version?</h3>\n                    <p class="text-gray-400 text-xs md:text-sm">Python 3.12+ with auto pip install support. All your requirements.txt packages will be installed automatically!</p>\n                </div>\n            </div>\n        </div>\n    </section>\n\n    <!-- CTA -->\n    <section class="py-16 md:py-20 px-4 md:px-6 text-center">\n        <div class="container mx-auto max-w-3xl">\n            <h2 class="text-2xl md:text-4xl font-bold mb-4 md:mb-6">Ready to <span class="gradient-text">Get Started</span>?</h2>\n            <p class="text-gray-400 text-sm md:text-base mb-8 md:mb-10">Join hundreds of developers hosting their bots for free!</p>\n            <div class="flex flex-col sm:flex-row gap-3 md:gap-4 justify-center">\n                <a href="https://t.me/SHAPPNO_FREE_HOSTING_BOT" target="_blank" class="btn-blue text-sm md:text-base w-full sm:w-auto justify-center">\n                    <i class="fab fa-telegram-plane"></i> Get Started Free\n                </a>\n                <a href="https://t.me/ff_maruf" target="_blank" class="btn-dark text-sm md:text-base w-full sm:w-auto justify-center">\n                    <i class="fab fa-telegram"></i> Contact Developer\n                </a>\n            </div>\n        </div>\n    </section>\n\n    <!-- Footer -->\n    <footer class="border-t border-gray-800 py-8 md:py-10 px-4 md:px-6">\n        <div class="container mx-auto max-w-6xl">\n            <div class="grid grid-cols-2 md:grid-cols-3 gap-6 md:gap-8 mb-6 md:mb-8">\n                <div class="col-span-2 md:col-span-1">\n                    <div class="flex items-center gap-2 md:gap-3 mb-3 md:mb-4">\n                        <div class="w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br from-blue-600 to-blue-400 rounded-lg md:rounded-xl flex items-center justify-center">\n                            <i class="fas fa-cloud-upload-alt text-white text-sm md:text-base"></i>\n                        </div>\n                        <span class="text-lg md:text-xl font-bold">SHAPPNO <span class="text-blue-400">HOSTING</span></span>\n                    </div>\n                    <p class="text-gray-500 text-xs md:text-sm">Free Python Bot Hosting Platform. Made with ❤️ in Bangladesh.</p>\n                </div>\n                <div>\n                    <h4 class="font-bold text-sm md:text-base mb-3 md:mb-4">Quick Links</h4>\n                    <ul class="text-gray-500 text-xs md:text-sm space-y-1.5 md:space-y-2">\n                        <li><a href="https://t.me/SHAPPNO_FREE_HOSTING_BOT" target="_blank" class="hover:text-blue-400">Telegram Bot</a></li>\n                        <li><a href="https://t.me/ff_maruf" target="_blank" class="hover:text-blue-400">Support</a></li>\n                        <li><a href="https://t.me/FF7X_SHAPPNO" target="_blank" class="hover:text-blue-400">Channel</a></li>\n                        <li><a href="https://t.me/FF7X_SHAPPNO_HELP" target="_blank" class="hover:text-blue-400">Group</a></li>\n                    </ul>\n                </div>\n                <div>\n                    <h4 class="font-bold text-sm md:text-base mb-3 md:mb-4">Contact</h4>\n                    <ul class="text-gray-500 text-xs md:text-sm space-y-1.5 md:space-y-2">\n                        <li><i class="fab fa-telegram-plane mr-2"></i> @ff_maruf</li>\n                        <li><i class="fas fa-globe mr-2"></i> SHAPPNO Hosting</li>\n                    </ul>\n                </div>\n            </div>\n            <div class="border-t border-gray-800 pt-4 md:pt-6 text-center text-gray-600 text-[10px] md:text-xs">\n                &copy; 2026 SHAPPNO HOSTING. All rights reserved.\n            </div>\n        </div>\n    </footer>\n\n</body>\n</html>', 'login.html': '<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>Login | SHAPPNO HOSTING</title>\n    <script src="https://cdn.tailwindcss.com"></script>\n    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">\n\n<style id="modern-hosting-ui">\n:root{--bg:#080d1b;--surface:#111a2e;--surface2:#17233b;--line:rgba(148,163,184,.18);--text:#eaf0ff;--muted:#9aa9c4;--accent:#00c2d7;--accent2:#8b5cf6;--radius:18px}\nhtml{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 12% 0%,rgba(0,194,215,.16),transparent 38%),radial-gradient(ellipse at 90% 10%,rgba(139,92,246,.12),transparent 32%),#080d1b!important;color:var(--text)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,\'Segoe UI\',sans-serif!important}\n.container,.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container{border-radius:var(--radius)!important}\n.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container,[class*=card]{background:linear-gradient(145deg,rgba(23,35,59,.96),rgba(15,24,42,.96))!important;border:1px solid var(--line)!important;box-shadow:0 18px 48px rgba(0,0,0,.24)!important}\nbutton,.btn,a.btn,input[type=submit]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}\nbutton:hover,.btn:hover,input[type=submit]:hover{transform:translateY(-2px);filter:brightness(1.09);box-shadow:0 8px 24px rgba(124,92,255,.22)}\nbutton,.btn-primary,input[type=submit],.primary-btn{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}\ninput,select,textarea{background:#0b1426!important;color:#edf3ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}input:focus,select:focus,textarea:focus{outline:none!important;border-color:#7c5cff!important;box-shadow:0 0 0 3px rgba(0,194,215,.16)!important}\na{color:#8eabff}table{border-color:var(--line)!important}th{color:#b8c7e5!important}td{border-color:var(--line)!important}\n::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:10px}\n@media(max-width:700px){.container{width:94%!important;padding-left:12px!important;padding-right:12px!important}.card,.panel{padding:16px!important}}\n</style>\n</head>\n<body class="bg-[#0a0c12] min-h-screen flex items-center justify-center p-4">\n    <div class="bg-[#12141c] rounded-2xl p-8 w-full max-w-md border border-blue-500/30 shadow-2xl">\n        <div class="text-center mb-8">\n            <div class="w-20 h-20 bg-gradient-to-tr from-blue-600 to-blue-400 rounded-2xl flex items-center justify-center mx-auto mb-4">\n                <i class="fas fa-cloud-upload-alt text-4xl text-white"></i>\n            </div>\n            <h1 class="text-3xl font-bold text-white">SHAPPNO <span class="text-blue-400">HOSTING</span></h1>\n            <p class="text-gray-400 text-sm mt-1">Premium Hosting Solution</p>\n        </div>\n        \n        {% if error %}\n        <div class="bg-red-500/20 border border-red-500 rounded-lg p-3 mb-4 text-red-400 text-sm text-center">\n            <i class="fas fa-exclamation-triangle mr-2"></i> {{ error }}\n        </div>\n        {% endif %}\n        \n        <form method="POST">\n            <div class="mb-4">\n                <label class="block text-gray-400 text-sm mb-2">Username</label>\n                <input type="text" name="username" required \n                    class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-blue-500 focus:outline-none transition">\n            </div>\n            <div class="mb-6">\n                <label class="block text-gray-400 text-sm mb-2">Password</label>\n                <input type="password" name="password" required\n                    class="w-full bg-[#0c0e14] border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-blue-500 focus:outline-none transition">\n            </div>\n            <button type="submit" \n                class="w-full bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-600 text-white font-bold py-3 rounded-lg transition transform hover:scale-105">\n                <i class="fas fa-sign-in-alt mr-2"></i> Login\n            </button>\n        </form>\n        \n        <div class="text-center mt-6">\n            <p class="text-gray-600 text-xs">\n                <i class="fas fa-shield-alt"></i> Secure Access Only\n            </p>\n        </div>\n    </div>\n</body>\n</html>', 'error.html': '<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>Server Error | SHAPPNO HOSTING</title>\n    <script src="https://cdn.tailwindcss.com"></script>\n    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">\n\n<style id="modern-hosting-ui">\n:root{--bg:#080d1b;--surface:#111a2e;--surface2:#17233b;--line:rgba(148,163,184,.18);--text:#eaf0ff;--muted:#9aa9c4;--accent:#00c2d7;--accent2:#8b5cf6;--radius:18px}\nhtml{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 12% 0%,rgba(0,194,215,.16),transparent 38%),radial-gradient(ellipse at 90% 10%,rgba(139,92,246,.12),transparent 32%),#080d1b!important;color:var(--text)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,\'Segoe UI\',sans-serif!important}\n.container,.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container{border-radius:var(--radius)!important}\n.card,.panel,.modal-content,.dashboard-card,.server-card,.login-box,.form-container,[class*=card]{background:linear-gradient(145deg,rgba(23,35,59,.96),rgba(15,24,42,.96))!important;border:1px solid var(--line)!important;box-shadow:0 18px 48px rgba(0,0,0,.24)!important}\nbutton,.btn,a.btn,input[type=submit]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}\nbutton:hover,.btn:hover,input[type=submit]:hover{transform:translateY(-2px);filter:brightness(1.09);box-shadow:0 8px 24px rgba(124,92,255,.22)}\nbutton,.btn-primary,input[type=submit],.primary-btn{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}\ninput,select,textarea{background:#0b1426!important;color:#edf3ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}input:focus,select:focus,textarea:focus{outline:none!important;border-color:#7c5cff!important;box-shadow:0 0 0 3px rgba(0,194,215,.16)!important}\na{color:#8eabff}table{border-color:var(--line)!important}th{color:#b8c7e5!important}td{border-color:var(--line)!important}\n::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:10px}\n@media(max-width:700px){.container{width:94%!important;padding-left:12px!important;padding-right:12px!important}.card,.panel{padding:16px!important}}\n</style>\n</head>\n<body class="bg-[#0a0c12] min-h-screen flex items-center justify-center p-4">\n    <div class="bg-[#12141c] rounded-2xl p-8 w-full max-w-md border text-center">\n        \n        {% if error_type == "expired" %}\n        <div class="w-20 h-20 bg-yellow-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4 border border-yellow-500">\n            <i class="fas fa-hourglass-end text-4xl text-yellow-500"></i>\n        </div>\n        <h1 class="text-2xl font-bold text-yellow-500 mb-2">⚠️ Server Expired</h1>\n        <p class="text-gray-400 mb-4">Your server subscription has ended.</p>\n        <p class="text-gray-500 text-sm">Contact admin to renew.</p>\n        \n        {% elif error_type == "deleted" %}\n        <div class="w-20 h-20 bg-red-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4 border border-red-500">\n            <i class="fas fa-trash-alt text-4xl text-red-500"></i>\n        </div>\n        <h1 class="text-2xl font-bold text-red-500 mb-2">❌ Server Not Found</h1>\n        <p class="text-gray-400 mb-4">This server has been deleted.</p>\n        <p class="text-gray-500 text-sm">Contact admin for details.</p>\n        \n        {% else %}\n        <div class="w-20 h-20 bg-gray-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4 border border-gray-500">\n            <i class="fas fa-question text-4xl text-gray-500"></i>\n        </div>\n        <h1 class="text-2xl font-bold text-gray-400 mb-2">Error</h1>\n        <p class="text-gray-500">Something went wrong.</p>\n        {% endif %}\n        \n        <a href="https://t.me/ff_maruf" target="_blank" \n           class="inline-flex items-center gap-2 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-600 text-white font-bold py-2.5 px-6 rounded-lg transition transform hover:scale-105 mt-6">\n            <i class="fab fa-telegram-plane"></i> Contact Admin\n        </a>\n    </div>\n</body>\n</html>'}
def render_template(name, **context):
    template = TEMPLATES[name]
    if "</head>" in template and "shappno-global-ui" not in template:
        template = template.replace("</head>", """
<style id="shappno-global-ui">
:root{color-scheme:dark;--sh-bg:#070b16;--sh-panel:#101a2d;--sh-panel2:#14213a;--sh-line:rgba(148,163,184,.18);--sh-text:#eef4ff;--sh-muted:#9aabc7;--sh-a:#00c2d7;--sh-b:#8b5cf6}
html{scroll-behavior:smooth}body{background:radial-gradient(ellipse at 8% 0%,rgba(139,108,255,.18),transparent 36%),radial-gradient(ellipse at 95% 8%,rgba(24,198,200,.12),transparent 30%),var(--sh-bg)!important;color:var(--sh-text)!important}
header,nav{backdrop-filter:blur(16px)}.card,.panel,.server-card,.pricing-card,.modal,.modal-content,.login-box,.dashboard-card,[class*="card"]{background:linear-gradient(145deg,rgba(20,33,58,.96),rgba(12,21,38,.98))!important;border:1px solid var(--sh-line)!important;border-radius:18px!important;box-shadow:0 16px 42px rgba(0,0,0,.22)!important}
button,.btn,a.btn,input[type=submit],[role=button]{border-radius:12px!important;transition:transform .18s ease,filter .18s ease,box-shadow .18s ease!important}
button:hover,.btn:hover,a.btn:hover,input[type=submit]:hover,[role=button]:hover{transform:translateY(-2px);filter:brightness(1.08);box-shadow:0 9px 26px rgba(139,108,255,.2)}
button[type=submit],.btn-blue,.btn-primary,.primary-btn,input[type=submit]{background:linear-gradient(115deg,#00a9c7,#7657f6)!important;color:#fff!important;border:0!important}
input,select,textarea{background:#091326!important;color:#eef4ff!important;border:1px solid rgba(148,163,184,.25)!important;border-radius:11px!important}
input:focus,select:focus,textarea:focus{outline:none!important;border-color:#8b6cff!important;box-shadow:0 0 0 3px rgba(139,108,255,.16)!important}
table{border-color:var(--sh-line)!important}th{color:#c5d2eb!important}td{border-color:var(--sh-line)!important}
a{transition:color .18s ease}::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:#344565;border-radius:9px}
@media(max-width:720px){.container{max-width:100%!important}.card,.panel,.server-card{border-radius:15px!important}}
</style>
<script id="shappno-smallcaps">
(function(){
  const map={a:'ᴀ',b:'ʙ',c:'ᴄ',d:'ᴅ',e:'ᴇ',f:'ꜰ',g:'ɢ',h:'ʜ',i:'ɪ',j:'ᴊ',k:'ᴋ',l:'ʟ',m:'ᴍ',n:'ɴ',o:'ᴏ',p:'ᴘ',q:'ǫ',r:'ʀ',s:'s',t:'ᴛ',u:'ᴜ',v:'ᴠ',w:'ᴡ',x:'x',y:'ʏ',z:'ᴢ'};
  function stylize(value){
    return value.replace(/[A-Za-z]+/g, word=>{
      if (/^(link|name)$/i.test(word) || /^https?$/i.test(word)) return word;
      return word[0].toUpperCase()+Array.from(word.slice(1).toLowerCase()).map(ch=>map[ch]||ch).join('');
    });
  }
  function walk(root){
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    const nodes=[]; while(walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(node=>{
      const parent=node.parentElement;
      if(!parent || parent.closest('a,input,textarea,select,option,code,pre,script,style,svg,[contenteditable="true"]')) return;
      if(!node.nodeValue.trim()) return;
      node.nodeValue=stylize(node.nodeValue);
    });
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',()=>walk(document.body)); else walk(document.body);
})();
</script>
</head>""", 1)
    return render_template_string(template, **context)

DATA_DIR = os.environ.get('DATA_DIR', '/app/data')
os.makedirs(DATA_DIR, exist_ok=True)
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
BOTS_DIR = os.path.join(DATA_DIR, 'bots')
CPU_HISTORY = {}
CRASH_COUNT = {}
NET_STATS = {}

os.makedirs(BOTS_DIR, exist_ok=True)

# ============================================
# রেট লিমিট
# ============================================

class RateLimiter:
    def check_rate(self, server_id, limit_percent):
        if server_id not in CPU_HISTORY:
            CPU_HISTORY[server_id] = []
        users = load_users()
        server = None
        for uname, data in users.items():
            if uname == 'admin': continue
            servers = data.get('servers', [])
            if not isinstance(servers, list): continue
            for s in servers:
                if isinstance(s, dict) and s.get('server_id') == server_id:
                    server = s
                    break
        if not server or server.get('status') != 'running':
            return False, 0
        pid = server.get('pid')
        if not pid: return False, 0
        try:
            proc = psutil.Process(pid)
            cpu = proc.cpu_percent(interval=1)
            now = time.time()
            CPU_HISTORY[server_id].append({'time': now, 'cpu': cpu})
            CPU_HISTORY[server_id] = [h for h in CPU_HISTORY[server_id] if now - h['time'] < 30]
            recent = [h['cpu'] for h in CPU_HISTORY[server_id] if now - h['time'] < 10]
            if recent:
                avg_cpu = sum(recent) / len(recent)
                if avg_cpu > limit_percent:
                    return True, avg_cpu
        except: pass
        return False, 0

rate_limiter = RateLimiter()

# ============================================
# অটো-রিস্টার্ট
# ============================================

def should_auto_restart(server_id):
    if server_id not in CRASH_COUNT:
        CRASH_COUNT[server_id] = {'count': 0, 'last_crash': time.time()}
    crash_info = CRASH_COUNT[server_id]
    if time.time() - crash_info['last_crash'] < 60:
        if crash_info['count'] >= 3:
            return False
    else:
        crash_info['count'] = 0
    crash_info['count'] += 1
    crash_info['last_crash'] = time.time()
    return True

# ============================================
# হেল্পার
# ============================================

def generate_random_password(length=10):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

def load_users():
    if not os.path.exists(USERS_FILE):
        default = {"admin": {"password": "SHAPPNO@2026", "role": "admin"}}
        save_users(default)
        return default
    with open(USERS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if 'admin' not in data:
        data['admin'] = {"password": "SHAPPNO@2026", "role": "admin"}
        save_users(data)
    return data

def save_users(data):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def get_server_dir(server_id):
    server_dir = os.path.join(BOTS_DIR, server_id)
    os.makedirs(server_dir, exist_ok=True)
    return server_dir

def check_server_valid(server_id):
    users = load_users()
    for uname, data in users.items():
        if uname == 'admin': continue
        servers = data.get('servers', [])
        if not isinstance(servers, list): continue
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                expiry = s.get('expiry', '')
                if expiry:
                    try:
                        exp_date = datetime.strptime(expiry, '%Y-%m-%d %H:%M:%S.%f')
                        if datetime.now() > exp_date:
                            return False, "expired"
                    except: pass
                return True, s
    return False, "deleted"

def get_server_by_id(server_id):
    users = load_users()
    for uname, data in users.items():
        if uname == 'admin': continue
        servers = data.get('servers', [])
        if not isinstance(servers, list): continue
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                return s, uname
    return None, None

def create_default_files(server_dir):
    main_py = os.path.join(server_dir, 'main.py')
    if not os.path.exists(main_py):
        with open(main_py, 'w', encoding='utf-8') as f:
            f.write('''# SHAPPNO HOSTING - Default Bot
import time

print("=" * 40)
print("Bot is running on SHAPPNO HOSTING")
print("Server is ready!")
print("=" * 40)

counter = 0
while True:
    counter += 1
    print(f"[{time.strftime('%H:%M:%S')}] Heartbeat #{counter} | Server active")
    time.sleep(10)
''')
    
    req_file = os.path.join(server_dir, 'requirements.txt')
    if not os.path.exists(req_file):
        with open(req_file, 'w', encoding='utf-8') as f:
            f.write('# Add your pip packages here\n')

# ============================================
# বট রান
# ============================================

def run_bot(server_id, main_file='main.py', requirements_file='requirements.txt'):
    server_dir = get_server_dir(server_id)
    main_path = os.path.join(server_dir, main_file)
    log_file = os.path.join(server_dir, 'output.log')
    python_exe = sys.executable
    
    def log(msg):
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"{msg}\n")
                f.flush()
        except: pass
    
    if not os.path.exists(main_path):
        return None, f"ERROR: {main_file} not found!"
    
    if os.path.exists(log_file):
        try: os.remove(log_file)
        except: open(log_file, 'w').close()
    
    ts = lambda: datetime.now().strftime('%I:%M:%S %p')
    
    server, _ = get_server_by_id(server_id)
    cpu_limit = server.get('cpu_limit', 80) if server else 80
    log(f"[{ts()}] Checking rate limit...")
    log(f"[{ts()}] Rate limit: {cpu_limit}%")
    log("")
    
    if requirements_file and requirements_file.strip():
        req_path = os.path.join(server_dir, requirements_file.strip())
        log(f"[{ts()}] Run: pip install -r {requirements_file}")
        log("")
        
        if os.path.exists(req_path):
            with open(req_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            lines = [l.strip() for l in content.split('\n') if l.strip() and not l.strip().startswith('#')]
            
            if lines:
                try:
                    proc = subprocess.Popen(
                        [python_exe, '-m', 'pip', 'install', '-r', os.path.abspath(req_path), '--disable-pip-version-check'],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1, universal_newlines=True,
                        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                    )
                    
                    for line in iter(proc.stdout.readline, ''):
                        if line.strip():
                            log(f"[{ts()}] {line.rstrip()}")
                    
                    proc.wait()
                    log("")
                    
                    if proc.returncode != 0:
                        log(f"[{ts()}] Some packages failed to install")
                    else:
                        log(f"[{ts()}] Requirements installation complete!")
                except Exception as e:
                    log(f"[{ts()}] pip error: {str(e)}")
            else:
                log(f"[{ts()}] {requirements_file} is empty, skipping...")
        else:
            log(f"[{ts()}] {requirements_file} not found, skipping...")
    else:
        log(f"[{ts()}] No requirements file set, skipping...")
    
    log("")
    log(f"[{ts()}] Run: python {main_file}")
    log(f"[{ts()}] Python {sys.version.split()[0]}")
    log("")
    
    try:
        main_path_abs = os.path.abspath(main_path)
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUNBUFFERED'] = '1'
        
        proc = subprocess.Popen(
            [python_exe, main_path_abs],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd=server_dir,
            text=True, encoding='utf-8', errors='replace',
            bufsize=1, env=env, universal_newlines=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        
        log(f"[{ts()}] Server marked as running")
        log(f"[{ts()}] PID: {proc.pid}")
        log("")
        
        def rate_monitor():
            while proc.poll() is None:
                time.sleep(5)
                exceeded, avg_cpu = rate_limiter.check_rate(server_id, cpu_limit)
                if exceeded:
                    log(f"[{datetime.now().strftime('%I:%M:%S %p')}] CPU Limit! {avg_cpu:.1f}% > {cpu_limit}%")
                    proc.terminate()
                    time.sleep(2)
                    if proc.poll() is None: proc.kill()
                    
                    users = load_users()
                    for uname, data in users.items():
                        if uname == 'admin': continue
                        servers = data.get('servers', [])
                        if not isinstance(servers, list): continue
                        for s in servers:
                            if isinstance(s, dict) and s.get('server_id') == server_id:
                                s['status'] = 'stopped'
                                s['pid'] = None
                                s['rate_limit_exceeded'] = True
                                s['stopped_by_user'] = False
                                save_users(users)
                                break
                    break
        
        threading.Thread(target=rate_monitor, daemon=True).start()
        
        def stream_output():
            try:
                with open(log_file, 'a', encoding='utf-8') as f:
                    for line in iter(proc.stdout.readline, ''):
                        if line:
                            line = line.rstrip('\n\r')
                            if line:
                                f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] {line}\n")
                                f.flush()
            except: pass
        
        threading.Thread(target=stream_output, daemon=True).start()
        
        return proc.pid, None
        
    except Exception as e:
        log(f"[{ts()}] Error: {str(e)}")
        return None, str(e)

def stop_bot_process(pid):
    try:
        if sys.platform == 'win32':
            subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
        else:
            os.kill(pid, 15)
        return True
    except: return False

def monitor_bot(server_id, pid):
    while True:
        try:
            if sys.platform == 'win32':
                result = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], capture_output=True, text=True)
                if str(pid) not in result.stdout:
                    break
            else:
                try: os.kill(pid, 0)
                except: break
        except: break
        time.sleep(5)
    
    server, _ = get_server_by_id(server_id)
    if not server: return
    if server.get('stopped_by_user'): return
    if server.get('rate_limit_exceeded'): return
    
    if should_auto_restart(server_id):
        time.sleep(3)
        new_pid, error = run_bot(server_id, server.get('main_file', 'main.py'), 
                                 server.get('requirements_file', 'requirements.txt'))
        if new_pid:
            users = load_users()
            for uname, data in users.items():
                if uname == 'admin': continue
                servers = data.get('servers', [])
                if not isinstance(servers, list): continue
                for s in servers:
                    if isinstance(s, dict) and s.get('server_id') == server_id:
                        s['status'] = 'running'
                        s['pid'] = new_pid
                        s['started_at'] = str(datetime.now())
                        s['rate_limit_exceeded'] = False
                        s['stopped_by_user'] = False
                        save_users(users)
                        break
            threading.Thread(target=monitor_bot, args=(server_id, new_pid), daemon=True).start()
    else:
        users = load_users()
        for uname, data in users.items():
            if uname == 'admin': continue
            servers = data.get('servers', [])
            if not isinstance(servers, list): continue
            for s in servers:
                if isinstance(s, dict) and s.get('server_id') == server_id:
                    s['status'] = 'stopped'
                    s['pid'] = None
                    save_users(users)
                    return

def get_process_stats(pid):
    try:
        proc = psutil.Process(pid)
        cpu = proc.cpu_percent(interval=0.5)
        mem = proc.memory_info()
        ram = mem.rss / (1024 * 1024)
        return {
            'cpu_percent': round(cpu, 1),
            'ram_mb': round(ram, 1),
            'ram_display': f"{ram:.1f} MB" if ram < 1024 else f"{ram/1024:.1f} GB",
        }
    except:
        return {'cpu_percent': 0, 'ram_mb': 0, 'ram_display': '0 MB'}

def get_network_stats(psutil_pid):
    try:
        proc = psutil.Process(psutil_pid)
        io = proc.io_counters()
        if io:
            read_kb = io.read_bytes / 1024
            write_kb = io.write_bytes / 1024
            return format_bytes(read_kb), format_bytes(write_kb)
    except: pass
    return "0 KB", "0 KB"

def format_bytes(kb):
    if kb < 1024: return f"{kb:.1f} KB"
    mb = kb / 1024
    if mb < 1024: return f"{mb:.1f} MB"
    gb = mb / 1024
    return f"{gb:.2f} GB"

# ============================================
# 🔥 পাবলিক API - সার্ভার তৈরি
# ============================================

@app.route('/api/create', methods=['GET'])
def api_create_server():
    username = request.args.get('username', '').strip()
    password = request.args.get('password', '').strip()
    server_type = request.args.get('type', 'python').strip()
    ram = request.args.get('ram', '1GB').strip()
    disk = request.args.get('disk', '1GB').strip()
    cpu_limit = int(request.args.get('cpu', '30'))
    days = int(request.args.get('days', '3'))
    
    if not password:
        password = generate_random_password(10)
    
    if not username:
        username = f"SHAPPNO_CODEX{random.randint(10000, 99999)}"
    
    if len(username) < 3:
        return jsonify({'status': 'error', 'message': 'Username must be at least 3 characters!'}), 400
    
    if len(password) < 4:
        return jsonify({'status': 'error', 'message': 'Password must be at least 4 characters!'}), 400
    
    if cpu_limit < 10 or cpu_limit > 100:
        return jsonify({'status': 'error', 'message': 'CPU limit must be between 10 and 100!'}), 400
    
    if days < 1 or days > 365:
        return jsonify({'status': 'error', 'message': 'Days must be between 1 and 365!'}), 400
    
    users = load_users()
    
    if username in users:
        return jsonify({'status': 'error', 'message': f"Username '{username}' already exists!"}), 400
    
    server_id = str(uuid.uuid4())[:8]
    expiry_date = datetime.now() + timedelta(days=days)
    
    create_default_files(get_server_dir(server_id))
    
    host = request.host
    is_local = host.startswith('localhost') or host.startswith('127.0.0.1') or host.startswith('192.168')
    scheme = 'http' if is_local else 'https'
    full_url = f"{scheme}://{host}/{server_id}/login"
    
    new_server = {
        'server_id': server_id,
        'login_url': f"/{server_id}/login",
        'dashboard_url': f"/{server_id}/home",
        'full_link': full_url,
        'type': server_type,
        'ram': ram, 'disk': disk,
        'status': 'stopped', 'pid': None,
        'created': str(datetime.now()),
        'expiry': str(expiry_date),
        'main_file': 'main.py',
        'requirements_file': 'requirements.txt',
        'cpu_limit': cpu_limit,
        'rate_limit_exceeded': False,
        'stopped_by_user': False
    }
    
    users[username] = {'password': password, 'role': 'user', 'servers': [new_server]}
    save_users(users)
    
    return jsonify({
        'status': 'success',
        'message': 'Panel created successfully!',
        'username': username,
        'password': password,
        'server_type': server_type,
        'ram': ram,
        'disk': disk,
        'cpu_limit': cpu_limit,
        'validity': f'{days} days',
        'expiry_date': expiry_date.strftime('%Y-%m-%d'),
        'full_url': full_url,
        'server_id': server_id
    }), 200

# ============================================
# রাউটস
# ============================================

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'SHAPPNO VPS BOT'})


@app.route('/')
def index():
    return render_template('landing.html')

@app.route('/landing')
def landing():
    return render_template('landing.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        users = load_users()
        if username == 'admin' and password == users.get('admin', {}).get('password'):
            session['user'] = 'admin'
            session['role'] = 'admin'
            return redirect(url_for('admin_dashboard'))
        return render_template('login.html', error="Invalid credentials!")
    return render_template('login.html', error=None)

@app.route('/<server_id>/login', methods=['GET', 'POST'])
def server_login(server_id):
    valid, result = check_server_valid(server_id)
    if not valid:
        return render_template('error.html', error_type=result if result else "deleted", server_link=server_id)
    
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        users = load_users()
        for uname, data in users.items():
            if uname == 'admin': continue
            servers = data.get('servers', [])
            if not isinstance(servers, list): continue
            for s in servers:
                if isinstance(s, dict) and s.get('server_id') == server_id:
                    if username == uname and password == data.get('password'):
                        session['user'] = uname
                        session['role'] = 'user'
                        session['current_server_id'] = server_id
                        return redirect(url_for('server_home', server_id=server_id))
                    else:
                        return render_template('login.html', error="Invalid credentials!")
        return render_template('login.html', error="Invalid login!")
    return render_template('login.html', error=None)

@app.route('/<server_id>/home')
def server_home(server_id):
    if 'user' not in session or session.get('role') != 'user':
        return redirect(url_for('server_login', server_id=server_id))
    if session.get('current_server_id') != server_id:
        session.clear()
        return redirect(url_for('server_login', server_id=server_id))
    
    valid, result = check_server_valid(server_id)
    if not valid:
        session.clear()
        return render_template('error.html', error_type=result if result else "deleted", server_link=server_id)
    
    return render_template('home.html', username=session['user'], current_server=result)

@app.route('/logout')
def logout():
    server_id = session.get('current_server_id')
    session.clear()
    if server_id:
        return redirect(url_for('server_login', server_id=server_id))
    return redirect(url_for('login'))

# ============================================
# অ্যাডমিন
# ============================================

@app.route('/admin')
def admin_dashboard():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    users = load_users()
    user_list = []
    total_servers = 0
    total_running = 0
    for uname, data in users.items():
        if uname == 'admin': continue
        servers = data.get('servers', [])
        if not isinstance(servers, list): servers = []
        running = sum(1 for s in servers if isinstance(s, dict) and s.get('status') == 'running')
        total_servers += len(servers)
        total_running += running
        user_list.append({
            'username': uname, 'password': data.get('password', ''),
            'servers': servers, 'server_count': len(servers), 'running_count': running
        })
    return render_template('admin.html', users=user_list, total_servers=total_servers, total_running=total_running)

@app.route('/admin/create_server', methods=['POST'])
def create_server():
    if 'user' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    username = data.get('username', '')
    password = data.get('password', '')
    server_type = data.get('server_type', 'python')
    ram = data.get('ram', '512MB')
    disk = data.get('disk', '1GB')
    expiry_days = int(data.get('expiry_days', 30))
    cpu_limit = int(data.get('cpu_limit', 80))
    
    if not username or not password:
        return jsonify({'error': 'Required!'}), 400
    
    users = load_users()
    server_id = str(uuid.uuid4())[:8]
    expiry_date = datetime.now() + timedelta(days=expiry_days)
    
    create_default_files(get_server_dir(server_id))
    
    new_server = {
        'server_id': server_id, 'link': server_id,
        'login_url': f"/{server_id}/login",
        'dashboard_url': f"/{server_id}/home",
        'full_link': request.host_url.rstrip('/') + f"/{server_id}/home",
        'type': server_type, 'ram': ram, 'disk': disk,
        'status': 'stopped', 'pid': None,
        'created': str(datetime.now()), 'expiry': str(expiry_date),
        'main_file': 'main.py', 'requirements_file': 'requirements.txt',
        'cpu_limit': cpu_limit, 'rate_limit_exceeded': False, 'stopped_by_user': False
    }
    
    if username not in users:
        users[username] = {'password': password, 'role': 'user', 'servers': []}
    
    users[username]['servers'].append(new_server)
    save_users(users)
    
    return jsonify({
        'success': True, 'username': username, 'password': password,
        'login_url': new_server['login_url'],
        'hostname': new_server['full_link'],
        'server_id': server_id
    })

@app.route('/admin/set_rate_limit/<server_id>', methods=['POST'])
def set_rate_limit(server_id):
    if 'user' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    cpu_limit = int(request.get_json().get('cpu_limit', 80))
    users = load_users()
    for uname, udata in users.items():
        if uname == 'admin': continue
        servers = udata.get('servers', [])
        if not isinstance(servers, list): continue
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                s['cpu_limit'] = cpu_limit
                save_users(users)
                return jsonify({'success': True, 'cpu_limit': cpu_limit})
    return jsonify({'error': 'Not found'}), 404

@app.route('/admin/delete_server/<username>/<server_id>', methods=['POST'])
def delete_server(username, server_id):
    if 'user' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    users = load_users()
    if username in users:
        servers = users[username].get('servers', [])
        if not isinstance(servers, list): servers = []
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                if s.get('pid'): stop_bot_process(s['pid'])
                try: shutil.rmtree(get_server_dir(server_id))
                except: pass
                break
        users[username]['servers'] = [s for s in servers if isinstance(s, dict) and s.get('server_id') != server_id]
        if len(users[username]['servers']) == 0:
            del users[username]
        save_users(users)
    return jsonify({'success': True})

# ============================================
# বট API
# ============================================

@app.route('/api/run/<server_id>', methods=['POST'])
def api_run(server_id):
    server, _ = get_server_by_id(server_id)
    if not server: return jsonify({'status': 'error', 'msg': 'Not found'})
    if server.get('status') == 'running': return jsonify({'status': 'error', 'msg': 'Already running!'})
    
    server['rate_limit_exceeded'] = False
    server['stopped_by_user'] = False
    
    pid, error = run_bot(server_id, server.get('main_file', 'main.py'), server.get('requirements_file', 'requirements.txt'))
    
    if pid:
        users = load_users()
        for uname, data in users.items():
            if uname == 'admin': continue
            servers = data.get('servers', [])
            if not isinstance(servers, list): continue
            for s in servers:
                if isinstance(s, dict) and s.get('server_id') == server_id:
                    s['status'] = 'running'
                    s['pid'] = pid
                    s['started_at'] = str(datetime.now())
                    save_users(users)
                    break
        threading.Thread(target=monitor_bot, args=(server_id, pid), daemon=True).start()
        return jsonify({'status': 'success', 'msg': 'Started!'})
    return jsonify({'status': 'error', 'msg': error or 'Failed'})

@app.route('/api/stop/<server_id>', methods=['POST'])
def api_stop(server_id):
    server, _ = get_server_by_id(server_id)
    if not server: return jsonify({'status': 'error', 'msg': 'Not found'})
    
    if server.get('pid'): stop_bot_process(server['pid'])
    
    users = load_users()
    for uname, data in users.items():
        if uname == 'admin': continue
        servers = data.get('servers', [])
        if not isinstance(servers, list): continue
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                s['status'] = 'stopped'
                s['pid'] = None
                s['stopped_by_user'] = True
                save_users(users)
                break
    
    log_file = os.path.join(get_server_dir(server_id), 'output.log')
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n[{datetime.now().strftime('%I:%M:%S %p')}] Server stopped by user\n")
    except: pass
    
    return jsonify({'status': 'success', 'msg': 'Stopped'})

@app.route('/api/logs/<server_id>')
def api_logs(server_id):
    log_file = os.path.join(get_server_dir(server_id), 'output.log')
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8') as f: logs = f.read()
    else: logs = ""
    return jsonify({'logs': logs})

@app.route('/api/clear_logs/<server_id>', methods=['POST'])
def api_clear_logs(server_id):
    log_file = os.path.join(get_server_dir(server_id), 'output.log')
    try:
        if os.path.exists(log_file):
            try: os.remove(log_file)
            except: open(log_file, 'w').close()
        return jsonify({'status': 'success', 'msg': 'Cleared'})
    except: return jsonify({'status': 'error'}), 500

@app.route('/api/command', methods=['POST'])
def api_command():
    data = request.get_json()
    cmd = data.get('cmd', '')
    server_id = data.get('server_id', '')
    log_file = os.path.join(get_server_dir(server_id), 'output.log')
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=get_server_dir(server_id), timeout=30,
                              creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        output = (result.stdout + result.stderr)[:2000]
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] $ {cmd}\n{output}\n")
        return jsonify({'status': 'success', 'output': output})
    except: return jsonify({'status': 'error', 'msg': 'Timeout'})

@app.route('/api/stats/<server_id>')
def api_stats(server_id):
    server, _ = get_server_by_id(server_id)
    if not server:
        return jsonify({'cpu': '0%', 'ram': '0 MB', 'uptime': '0h', 'status': 'unknown', 'cpu_limit': 80, 'net_in': '0 KB', 'net_out': '0 KB'})
    
    uptime, cpu, ram, net_in, net_out = "0h 0m", "0%", "0 MB", "0 KB", "0 KB"
    
    if server.get('status') == 'running' and server.get('pid'):
        stats = get_process_stats(server['pid'])
        cpu = f"{stats['cpu_percent']}%"
        ram = stats['ram_display']
        net_in, net_out = get_network_stats(server['pid'])
    
    if server.get('status') == 'running' and server.get('started_at'):
        try:
            start = datetime.strptime(server['started_at'], '%Y-%m-%d %H:%M:%S.%f')
            diff = datetime.now() - start
            if diff.days > 0: uptime = f"{diff.days}d {diff.seconds//3600}h"
            else:
                h, m, s = diff.seconds // 3600, (diff.seconds % 3600) // 60, diff.seconds % 60
                uptime = f"{h}h {m}m {s}s"
        except: pass
    
    return jsonify({'cpu': cpu, 'ram': ram, 'uptime': uptime, 'net_in': net_in, 'net_out': net_out, 'cpu_limit': server.get('cpu_limit', 80), 'status': server.get('status', 'stopped')})

# ============================================
# পাসওয়ার্ড চেঞ্জ
# ============================================

@app.route('/api/change_password/<server_id>', methods=['POST'])
def api_change_password(server_id):
    if 'user' not in session: return jsonify({'error': 'Please login first!'}), 403
    data = request.get_json()
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')
    
    if not current_password or not new_password: return jsonify({'error': 'All fields are required!'})
    if len(new_password) < 4: return jsonify({'error': 'Password must be at least 4 characters!'})
    
    users = load_users()
    username = session.get('user')
    
    if username in users:
        if users[username].get('password') == current_password:
            users[username]['password'] = new_password
            save_users(users)
            return jsonify({'success': True, 'msg': 'Password changed!'})
        return jsonify({'error': 'Current password is incorrect!'})
    return jsonify({'error': 'User not found!'}), 404

# ============================================
# 🔥 GITHUB API (Git ছাড়া Python Download)
# ============================================

@app.route('/api/github/deploy/<server_id>', methods=['POST'])
def api_github_deploy(server_id):
    """Download GitHub repo without git - using Python requests"""
    data = request.get_json()
    repo_url = data.get('repo_url', '').strip()
    access_token = data.get('access_token', '').strip()
    is_private = data.get('is_private', False)
    
    if not repo_url:
        return jsonify({'status': 'error', 'msg': 'Repository URL is required!'}), 400
    
    server_dir = get_server_dir(server_id)
    log_file = os.path.join(server_dir, 'github_deploy.log')
    
    # Clear old deploy log
    try:
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] Starting GitHub deployment...\n")
            f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] Repository: {repo_url}\n")
            f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] Type: {'Private' if is_private else 'Public'}\n")
            f.write("─" * 40 + "\n")
    except:
        pass
    
    def deploy_thread():
        try:
            import requests
            import shutil
            
            def deploy_log(msg):
                try:
                    with open(log_file, 'a', encoding='utf-8') as f:
                        f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] {msg}\n")
                        f.flush()
                except:
                    pass
            
            deploy_log("Preparing deployment...")
            
            # Parse GitHub URL → owner/repo/branch
            # Support: https://github.com/user/repo or https://github.com/user/repo.git
            # Also: https://github.com/user/repo/tree/branch
            
            clean_url = repo_url.replace('.git', '').rstrip('/')
            
            # Extract owner and repo
            if 'github.com' not in clean_url:
                deploy_log("❌ Error: Only GitHub URLs are supported!")
                return
            
            parts = clean_url.split('github.com/')[-1].split('/')
            
            if len(parts) < 2:
                deploy_log("❌ Error: Invalid GitHub URL format!")
                return
            
            owner = parts[0]
            repo = parts[1]
            branch = 'main'  # default branch
            
            # Check if branch is specified (tree/branch_name)
            if len(parts) > 3 and parts[2] == 'tree':
                branch = parts[3]
            
            deploy_log(f"Owner: {owner}")
            deploy_log(f"Repository: {repo}")
            deploy_log(f"Branch: {branch}")
            deploy_log(f"Downloading ZIP archive...")
            
            # Build API URL
            api_url = f"https://api.github.com/repos/{owner}/{repo}/zipball/{branch}"
            
            headers = {'Accept': 'application/vnd.github.v3+json'}
            if is_private and access_token:
                headers['Authorization'] = f'token {access_token}'
                deploy_log("Using access token for authentication")
            
            # Download ZIP
            response = requests.get(api_url, headers=headers, stream=True, timeout=60)
            
            if response.status_code == 200:
                deploy_log("✓ Repository downloaded successfully!")
                deploy_log("Extracting files...")
                
                # Save to temp zip
                temp_zip = os.path.join(server_dir, '_github_temp.zip')
                with open(temp_zip, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                # Extract
                try:
                    with zipfile.ZipFile(temp_zip, 'r') as zf:
                        # GitHub zipball has a root folder like: owner-repo-commit_hash
                        # Extract everything inside that folder
                        root_folder = zf.namelist()[0].split('/')[0]
                        
                        for member in zf.namelist():
                            # Skip the root folder
                            relative_path = '/'.join(member.split('/')[1:])
                            if not relative_path:
                                continue
                            
                            target_path = os.path.join(server_dir, relative_path)
                            
                            if member.endswith('/'):
                                # Directory
                                os.makedirs(target_path, exist_ok=True)
                            else:
                                # File
                                os.makedirs(os.path.dirname(target_path), exist_ok=True)
                                with zf.open(member) as source, open(target_path, 'wb') as target:
                                    shutil.copyfileobj(source, target)
                                deploy_log(f"  ✓ {relative_path}")
                    
                    deploy_log("")
                    deploy_log("✅ Deployment completed successfully!")
                    deploy_log(f"Files extracted to: {server_dir}")
                    
                except Exception as e:
                    deploy_log(f"❌ Extraction error: {str(e)}")
                finally:
                    # Clean up temp zip
                    try:
                        os.remove(temp_zip)
                    except:
                        pass
                    
            elif response.status_code == 404:
                deploy_log("❌ Error: Repository not found!")
                deploy_log("Check if the URL is correct and the repo is accessible")
            elif response.status_code == 401:
                deploy_log("❌ Error: Authentication failed!")
                deploy_log("Check your access token (for private repos)")
            elif response.status_code == 403:
                deploy_log("❌ Error: Rate limit exceeded or access denied!")
                deploy_log("Try again later or use an access token")
            else:
                deploy_log(f"❌ Error: HTTP {response.status_code}")
                deploy_log(f"Response: {response.text[:200]}")
            
        except requests.exceptions.Timeout:
            try:
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] ❌ Error: Connection timeout! Check your internet.\n")
            except:
                pass
        except Exception as e:
            try:
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{datetime.now().strftime('%I:%M:%S %p')}] ❌ Error: {str(e)}\n")
            except:
                pass
    
    threading.Thread(target=deploy_thread, daemon=True).start()
    return jsonify({'status': 'success', 'msg': 'Deployment started! Check terminal for progress.'})

@app.route('/api/github/logs/<server_id>')
def api_github_logs(server_id):
    """Get GitHub deployment logs"""
    log_file = os.path.join(get_server_dir(server_id), 'github_deploy.log')
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = f.read()
        except:
            logs = "> Ready for deployment..."
    else:
        logs = "> Ready for deployment..."
    return jsonify({'logs': logs})

@app.route('/api/github/clear_logs/<server_id>', methods=['POST'])
def api_github_clear_logs(server_id):
    """Clear GitHub deployment logs"""
    log_file = os.path.join(get_server_dir(server_id), 'github_deploy.log')
    try:
        if os.path.exists(log_file):
            os.remove(log_file)
        return jsonify({'status': 'success'})
    except:
        return jsonify({'status': 'error'}), 500

# ============================================
# ফাইল API
# ============================================

@app.route('/api/files/<server_id>')
def api_files(server_id):
    folder = request.args.get('folder', '')
    server_dir = get_server_dir(server_id)
    if folder:
        server_dir = os.path.join(server_dir, folder)
        if not os.path.abspath(server_dir).startswith(os.path.abspath(get_server_dir(server_id))):
            return jsonify({'files': []})
    if not os.path.exists(server_dir): return jsonify({'files': []})
    
    files = []
    try:
        for item in os.listdir(server_dir):
            item_path = os.path.join(server_dir, item)
            files.append({'name': item, 'is_dir': os.path.isdir(item_path), 'size': os.path.getsize(item_path) if os.path.isfile(item_path) else 0, 'modified': datetime.fromtimestamp(os.path.getmtime(item_path)).strftime('%Y-%m-%d %H:%M')})
    except: pass
    return jsonify({'files': files})

@app.route('/api/file/<server_id>', methods=['GET'])
def api_get_file(server_id):
    filename = request.args.get('filename', '')
    filepath = os.path.join(get_server_dir(server_id), filename)
    if os.path.exists(filepath) and os.path.isfile(filepath):
        with open(filepath, 'r', encoding='utf-8') as f: return jsonify({'content': f.read()})
    return jsonify({'error': 'Not found'}), 404

@app.route('/api/file/<server_id>', methods=['POST'])
def api_save_file(server_id):
    data = request.get_json()
    filepath = os.path.join(get_server_dir(server_id), data.get('filename', ''))
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f: f.write(data.get('content', ''))
    return jsonify({'success': True})

@app.route('/api/file/<server_id>', methods=['DELETE'])
def api_delete_file(server_id):
    data = request.get_json()
    filepath = os.path.join(get_server_dir(server_id), data.get('filename', ''))
    if os.path.exists(filepath):
        if os.path.isdir(filepath): shutil.rmtree(filepath)
        else: os.remove(filepath)
    return jsonify({'success': True})

@app.route('/api/upload/<server_id>', methods=['POST'])
def api_upload(server_id):
    if 'file' not in request.files: return jsonify({'error': 'No file'}), 400
    folder = request.form.get('folder', '')
    server_dir = get_server_dir(server_id)
    if folder:
        server_dir = os.path.join(server_dir, folder)
        os.makedirs(server_dir, exist_ok=True)
    file = request.files['file']
    file.save(os.path.join(server_dir, file.filename))
    return jsonify({'success': True})

@app.route('/api/create_folder/<server_id>', methods=['POST'])
def api_create_folder(server_id):
    data = request.get_json()
    os.makedirs(os.path.join(get_server_dir(server_id), data.get('foldername', '')), exist_ok=True)
    return jsonify({'success': True})

@app.route('/api/rename/<server_id>', methods=['POST'])
def api_rename(server_id):
    d = request.get_json()
    server_dir = get_server_dir(server_id)
    old_path = os.path.join(server_dir, d.get('old_name', ''))
    new_path = os.path.join(server_dir, d.get('new_name', ''))
    if os.path.exists(old_path):
        os.rename(old_path, new_path)
        return jsonify({'success': True})
    return jsonify({'error': 'Not found'}), 404

@app.route('/api/unzip/<server_id>', methods=['POST'])
def api_unzip(server_id):
    data = request.get_json()
    zip_path = os.path.join(get_server_dir(server_id), data.get('filename', ''))
    if os.path.exists(zip_path) and zip_path.endswith('.zip'):
        try:
            with zipfile.ZipFile(zip_path, 'r') as zf: zf.extractall(os.path.dirname(zip_path))
            return jsonify({'status': 'success', 'msg': 'Extracted!'})
        except Exception as e: return jsonify({'status': 'error', 'msg': str(e)})
    return jsonify({'status': 'error', 'msg': 'Invalid zip'}), 400

@app.route('/api/get_startup/<server_id>')
def api_get_startup(server_id):
    server, _ = get_server_by_id(server_id)
    if server: return jsonify({'main_file': server.get('main_file', 'main.py'), 'requirements_file': server.get('requirements_file', 'requirements.txt')})
    return jsonify({'main_file': 'main.py', 'requirements_file': 'requirements.txt'})

@app.route('/api/set_startup/<server_id>', methods=['POST'])
def api_set_startup(server_id):
    d = request.get_json()
    users = load_users()
    for uname, udata in users.items():
        if uname == 'admin': continue
        servers = udata.get('servers', [])
        if not isinstance(servers, list): continue
        for s in servers:
            if isinstance(s, dict) and s.get('server_id') == server_id:
                s['main_file'] = d.get('main_file', 'main.py')
                s['requirements_file'] = d.get('requirements_file')
                save_users(users)
                return jsonify({'success': True})
    return jsonify({'error': 'Not found'}), 404

# ============================================
# স্টার্ট
# ============================================




def start_telegram_bot():
    """Run the original Telegram bot from app.py; bot logic stays in app.py."""
    try:
        import app as telegram_bot
        telegram_bot.main()
    except Exception:
        logging.exception("Telegram bot failed to start")

if __name__ == '__main__':
    try:
        import app as telegram_bot
        bot_configured = bool(telegram_bot.BOT_TOKEN and telegram_bot.BOT_TOKEN != 'BOT_TOKEN')
    except Exception:
        bot_configured = False
    if bot_configured:
        threading.Thread(target=start_telegram_bot, daemon=True, name='telegram-bot').start()
    else:
        logging.warning('BOT_TOKEN environment variable is missing; website will start without Telegram bot.')
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False, threaded=True)
