from dotenv import load_dotenv
from typing_extensions import TypedDict
from typing import Optional, Literal
from langgraph.graph import StateGraph, START, END
from openai import OpenAI
from langgraph.checkpoint.mongodb import MongoDBSaver
import uuid

load_dotenv()
# llm= init_chat_model(
#     model="gpt-4.1-mini",
#     model_provider="openai"
# )
user_sessions={}
client=OpenAI()

class State(TypedDict):
    user_query:str
    llm_output:Optional[str]
    is_good:Optional[bool]



def chatbot(state:State):
    print("\n\nchatbot sate:",state)
    response=client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role":"user", "content":state.get("user_query")}])
    
    state["llm_output"]=response.choices[0].message.content
    return state
#automated the part of evaluation if the response is good or not.
def evaluate_response(state:State)->Literal["chatbot_gemini","endnode"]:
    print("\n\nevaluation sate:",state)
    output=state.get("llm_output","")
    if output and len(output)>10 and "Sorry,I don't know" not in output:  # if False then it will return chatbot_gemini
        state["is_good"]=True
        return "endnode"
    else:
        state["is_good"]=False
        return "chatbot_gemini"

def chatbot_gemini(state:State):
    print("\n\nchatbot_gemini sate:",state)
    response=client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role":"user", "content":state.get("user_query")}])
    
    state["llm_output"]=response.choices[0].message.content
    return state


def endnode(state:State):
    print("\n\nend node:",state)
    return state
graph_builder=StateGraph(State)

graph_builder.add_node("chatbot",chatbot)
graph_builder.add_node("chatbot_gemini",chatbot_gemini)
graph_builder.add_node("endnode",endnode)

graph_builder.add_edge(START, "chatbot")
graph_builder.add_conditional_edges("chatbot", evaluate_response) # second one shouldbe actual node not a name in double qoutes
graph_builder.add_edge("chatbot_gemini","endnode")
graph_builder.add_edge("endnode",END)

graph=graph_builder.compile()

def compile_graph_with_checkpointer(checkpointer):
    return graph_builder.compile(checkpointer=checkpointer)

# this part is done to automate user and their data when the llm is in production use.
def get_thread_id(user_id):
    if user_id not in user_sessions:
        user_sessions[user_id]=str(uuid.uuid4())
    return user_sessions[user_id]


user_id="user1"
thread_id= get_thread_id(user_id)
config = {
    "configurable":{
        "thread_id":thread_id
    }
}


DB_URI="mongodb://admin:admin@localhost:27017"
with MongoDBSaver.from_conn_string(DB_URI) as checkpointer:
    graph_with_checkpointer = compile_graph_with_checkpointer(checkpointer=checkpointer)


updated_state=graph_with_checkpointer.invoke(
    State({"user_query":"Hello"}),
    config,
)


for chunk in graph_with_checkpointer.stream(
    State({"user_query":"Hello"}),
    config,
    stream_mode="values"
):
    chunk["message"][-1].pretty_print()

    # updated_state = graph_with_checkpointer.invoke(
    #     State({"user_query":"My name is Harsh"}),
    #     config,
    #     )

    #print("\n\nUpdated State: \n",updated_state)

# START -chatbot->END
# state = {message: ["hey there"]}

#node runs: chatbot(state:["hey there"])->["Hi, This is a message from Chatbot Node"]

# Checkpointer(harsh) = hey, My name is harsh