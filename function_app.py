import azure.functions as func
from gallery import configured_store, create_app
from editions import publish

collection = configured_store()
gateway = func.WsgiMiddleware(create_app(collection).wsgi_app)
app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


@app.route(route="{*path}", methods=["GET","POST"])
def gallery_http(req: func.HttpRequest, context: func.Context):
    return gateway.handle(req, context)


@app.timer_trigger(arg_name="tick", schedule="%GLAZE_INTERVAL%", use_monitor=True)
def new_edition(tick: func.TimerRequest):
    publish(collection, "Azure timer")
