/* popup.js — shows current tab's detected app and AI provider status */

(function () {
  'use strict';

  var PROVIDER_LABELS = {
    gemini: 'Google Gemini',
    ollama: 'Ollama (local)',
    claude: 'Claude (Anthropic)',
    openai: 'OpenAI',
    mcp: 'MCP Server'
  };

  function guessAppFromUrl(url) {
    var map = {
      'task_tracker': 'Task Tracker',
      'checklist_builder': 'Checklist Builder',
      'work_log': 'Work Log',
      'prompt_builder': 'Prompt Builder',
      'mind_map': 'Mind Map',
      'text2md': 'Text to Markdown',
      'world_clock': 'World Clock',
      'json_yaml_tools': 'JSON/YAML Tools',
      'diff_viewer': 'Diff Viewer',
      'flow_builder': 'Flow Builder',
      'text_to_flow': 'Text to Flow',
      'workflow_diagram_builder': 'Workflow Diagram Builder',
      'hub': 'Tools Hub'
    };
    for (var key in map) {
      if (url.toLowerCase().indexOf(key) !== -1) return map[key];
    }
    return 'HTML Tool';
  }

  function setStatus(dotClass, labelText) {
    document.getElementById('status-dot').className = 'status-dot ' + dotClass;
    document.getElementById('status-label').textContent = labelText;
  }

  function init() {
    chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
      var tab = tabs && tabs[0];
      var url = tab ? (tab.url || '') : '';
      var isFile = url.startsWith('file://');
      var isLocal = url.startsWith('http://localhost:5500');

      document.getElementById('app-section').style.display = 'block';

      if (!isFile && !isLocal) {
        setStatus('gray', 'Open a local HTML tool to use AI Assist');
        document.getElementById('app-name').textContent = 'Not a supported page';
        return;
      }

      document.getElementById('app-name').textContent = guessAppFromUrl(url);

      // Ping the content script to confirm it's actually running on this tab.
      // If file:// access isn't granted, the content script won't be injected
      // and sendMessage will fire lastError — that's when we show the warning.
      chrome.tabs.sendMessage(tab.id, { type: 'PING' }, function (response) {
        if (chrome.runtime.lastError || !response) {
          setStatus('yellow', isFile ? 'File URL access not enabled' : 'Extension not active');
          document.getElementById('warning-section').style.display = 'block';
        } else {
          setStatus('green', 'Active on this page');
        }
      });
    });

    chrome.storage.sync.get(['aiProvider', 'aiKey', 'ollamaUrl', 'mcpUrl'], function (s) {
      var provider = s.aiProvider || 'gemini';
      var hasKey = (provider === 'ollama' && s.ollamaUrl) ||
                   (provider === 'mcp'    && s.mcpUrl)    ||
                   (s.aiKey && s.aiKey.trim().length > 10);

      document.getElementById('provider-status').textContent =
        'Provider: ' + (PROVIDER_LABELS[provider] || provider) + (hasKey ? ' ✓' : ' — not configured');

      if (!hasKey) {
        document.getElementById('no-key-section').style.display = 'block';
      }
    });

    document.getElementById('open-options').addEventListener('click', function () {
      chrome.runtime.openOptionsPage();
    });
  }

  init();

})();
