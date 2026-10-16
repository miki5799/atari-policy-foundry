# Begrenzte offizielle Konfigurationsbelege

Quelle: https://developers.openai.com/codex/config-reference/
Abgerufen: 2026-10-16. Aktuelle Dokumentation, kein historischer Versionsbeweis für CLI 0.160.0.

## features.shell_tool

key: "features.shell_tool",
      type: "boolean",
      description: "Enable command execution tools (stable; on by default).",
    },

## features.unified_exec

key: "features.unified_exec",
      type: "boolean",
      description:
        "Use resumable command execution (stable; enabled on all platforms). User opt-outs are ignored. Managed requirements can disable resumable processes and `write_stdin`, leaving one-shot `exec_command` available.",
    },

## tools.view_image

key: "tools.view_image",
      type: "boolean",
      description: "Enable the local-image attachment tool `view_image`.",
    },

## model_providers.<id>.base_url

key: "model_providers.<id>.base_url",
      type: "string",
      description: "API base URL for the model provider.",
    },

## model_providers.<id>.wire_api

key: "model_providers.<id>.wire_api",
      type: "responses",
      description:
        "Protocol used by the provider. `responses` is the only supported value, and it is the default when omitted.",
    },

## model_providers.<id>.env_key

key: "model_providers.<id>.env_key",
      type: "string",
      description: "Environment variable supplying the provider API key.",
    },

## model_providers.<id>.requires_openai_auth

key: "model_providers.<id>.requires_openai_auth",
      type: "boolean",
      description:
        "The provider uses OpenAI authentication (defaults to false).",
    },

## model_catalog_json

key: "model_catalog_json",
      type: "string (path)",
      description:
        "Optional path to a JSON model catalog loaded on startup. A selected `$CODEX_HOME/profile-name.config.toml` profile file can override this per profile.",
    },

## check_for_update_on_startup

key: "check_for_update_on_startup",
      type: "boolean",
      description:
        "Check for Codex updates on startup (set to false only when updates are centrally managed).",
    },


