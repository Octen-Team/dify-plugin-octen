# Octen for Dify

Live web data for Dify workflows and agents: web, news, business, place, image, design and video search, plus page extraction, from [Octen](https://octen.ai).

Source: https://github.com/Octen-Team/dify-plugin-octen

## Setup

1. Create an API key on the [Octen API platform](https://octen.ai/platform/api-keys).
2. In Dify, open **Plugins**, find **Octen** in the Marketplace and install it.
3. Open the plugin, choose **Authorize**, paste the API key and save. Dify checks the key when you save; the check is not billed.

The plugin connects only to `https://api.octen.ai`.

## Tools

| Tool | What it returns |
| --- | --- |
| Web Search | Ranked web pages with a highlight of the most relevant passage |
| Web Search Premier | The same, with deeper retrieval and more careful reranking, for pages that are hard to find |
| Broad Search | Results for several sub-queries generated from one question, grouped per sub-query |
| News Search | Recent news articles, plus storylines that group related coverage |
| Business Search | Company and person cards (profile, financials, key people, recent activity) and ranked sources |
| Pulse Search | The pages a query most likely points to, such as docs or an official site |
| Place Search | Place cards with address, coordinates, phone, opening hours and rating |
| Image Search | Images that match a description, or that look like a reference image |
| Video Search | Videos that match a description. Needs Video Search access: contact Octen to request it |
| Design Search | Screenshots of real web pages, app screens and slides with their design values, plus related web pages |
| Extract | The clean content of 1 to 20 web pages, or only the passages that answer a question |
| Octen Web Search (Legacy) | The web search tool from plugin versions 0.0.x, kept so existing workflows keep working. Use Web Search for new ones |

Each tool returns two outputs:

- `result`: the full API response as an object, for later nodes in a workflow. The built-in `json` output carries no results.
- `text`: a short list of titles, links and snippets, for a model to read. Search results are cut at 4,000 characters and Extract at 20,000; `result` always has everything.

In an agent on Dify 1.14 or later, the model reads only `text`, so a search adds a few thousand characters to its context rather than the whole response. Earlier Dify versions also pass `result` to the model.

## Upgrading from 0.0.x

Your saved API key and existing **Octen Web Search** nodes keep working: the tool is kept as **Octen Web Search (Legacy)**, with the same inputs and the same `json` and `text` outputs. New tools return their data in the `result` output instead; see below.

## Use in a workflow

Add a tool node, pick an Octen tool and fill in its inputs. Inputs such as the query come from earlier nodes; settings such as result count, domains, time range and language are set on the node. Empty settings use the API defaults. Read results from the node's `result` output, for example `result.data` of Web Search.

## Use in an agent

Add the Octen tools you want to the agent. The model fills in the query (and the URLs for Extract, a reference image URL for Image Search, or the coordinates for Place Search); the settings you set on each tool stay fixed. Web Search, Web Search Premier, Broad Search and Image Search also take the user's approximate location (city, region, country and time zone), which the model fills in when the location matters to the question; to tell it where the user is, say so in the agent's instructions, for example "The user is in San Francisco, California, US." Empty fields are not sent, and the API checks the values. Adding only the tools the agent needs keeps the model's tool list short.

## Inputs that are checked before any request

- Extract takes 1 to 20 `http` or `https` URLs, one per line or separated by commas. Commas inside a URL are kept.
- Place Search takes both latitude and longitude, or neither (then name the area in the query, such as "coffee in Shibuya"); a radius needs both.
- Image Search takes a query or a reference image URL (not both), and takes at most 10 included or excluded domains. Its count is 1 to 30.
- Numbers must fall in the range shown for each setting.

The plugin does not retry failed requests, so a call is never billed twice. The error says when you can retry.

## Billing

Every tool call is billed by Octen at the rate of the API it uses; see [Octen pricing](https://docs.octen.ai/overview/pricing). Saving or checking the API key is not billed.

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Support

- Email: support@octen.ai
- Issues: https://github.com/Octen-Team/dify-plugin-octen/issues
- API reference: https://docs.octen.ai

## License

MIT
