from dify_plugin import DifyPluginEnv, Plugin

# Broad Search can take up to 120 seconds.
plugin = Plugin(DifyPluginEnv(MAX_REQUEST_TIMEOUT=150))

if __name__ == "__main__":
    plugin.run()
