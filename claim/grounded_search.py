"""Live API search discovers URLs; model-suggested amounts are never accepted."""
import asyncio
import os
from google.genai import types


async def discover_sources(client,query,domains,telemetry):
    maxcalls=int(os.getenv('MAX_GROUNDING_CALLS','30'))
    calls=telemetry.setdefault('grounding_calls',0)
    if calls>=maxcalls: return []
    telemetry['grounding_calls']=calls+1
    tool=types.FunctionDeclaration(name='record_source_urls',description='Return original retailer product URLs found by Google Search. Do not include prices or search-engine redirect URLs.',
        parameters={'type':'OBJECT','properties':{'urls':{'type':'ARRAY','items':{'type':'STRING'}}},'required':['urls']})
    config=types.LiveConnectConfig(response_modalities=['AUDIO'],
        tools=[types.Tool(google_search=types.GoogleSearch()),types.Tool(function_declarations=[tool])],
        system_instruction='Use Google Search to discover sources, then call record_source_urls. Submit actual original retailer URLs. Do not invent URLs, speak prices, or infer prices from memory. Empty results are acceptable.')
    async def run():
        async with client.aio.live.connect(model=os.getenv('LIVE_MODEL','gemini-3.8-live'),config=config) as session:
            text='Find in-stock physical product listings for '+query+'. Retailer domains allowed: '+', '.join(domains)+'. Look for both new and used listings. Return at most five original product URLs using record_source_urls.'
            await session.send_client_content(turns=types.Content(role='user',parts=[types.Part(text=text)]),turn_complete=True)
            while True:
                async for response in session.receive():
                    if response.usage_metadata:
                        telemetry['model_usage'].append(dict(stage='source_discovery',usage=response.usage_metadata.model_dump(mode='json')))
                    if response.tool_call:
                        for fc in response.tool_call.function_calls or []:
                            if fc.name=='record_source_urls':
                                urls=(fc.args or {}).get('urls',[])
                                result=[url for url in urls if isinstance(url,str) and len(url)<2000][:5]
                                await session.send_tool_response(function_responses=[types.FunctionResponse(id=fc.id,name=fc.name,response={'received':len(result)})])
                                return result
    try:return await asyncio.wait_for(run(),25)
    except (Exception,asyncio.TimeoutError):return []
