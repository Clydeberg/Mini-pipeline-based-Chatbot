from dotenv import load_dotenv
from typing_extensions import TypedDict
from typing import Optional, Literal
from langgraph.graph import StateGraph, START, END
from openai import OpenAI


load_dotenv()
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

def evaluate_response(state:State)->Literal["chatbot_gemini","endnode"]:
    print("\n\nevaluation sate:",state)
    output=state.get("llm_output","")
    if output and len(output)>10 and "Sorry,I don't know" not in output:  # if False then it will return chatbot_gemini
        state["is_good"]=True
        return "endnode"
    else:
        state["is_good"]=False
        return "chatbot_gemini"
   
# '''
# def evaluate_response(state: State) -> Literal["chatbot_gemini", "endnode"]:
#     print("evaluation state:", state)

#     evaluation_prompt = f"""
#     Evaluate the following answer:

#     Question: {state["user_query"]}
#     Answer: {state["llm_output"]}

#     Reply only YES if the answer is correct and helpful, otherwise NO.
#     """

#     eval_response = client.chat.completions.create(
#         model="gpt-4.1-mini",
#         messages=[{"role": "user", "content": evaluation_prompt}]
#     )

#     decision = eval_response.choices[0].message.content.strip().upper()

#     if decision == "YES":
#         state["is_good"] = True
#         return "endnode"
#     else:
#         state["is_good"] = False
#         return "chatbot_gemini"

# '''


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

updated_state=graph.invoke(State({"user_query":"what is 2+2"}))

print(updated_state)