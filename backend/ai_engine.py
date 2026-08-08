import os
import json
import time

from dotenv import load_dotenv
from openai import OpenAI

from tools import (
    TOOLS_SCHEMA,
    AVAILABLE_FUNCTIONS,
)

from rag_engine import (
    search_document,
)


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

load_dotenv(
    os.path.join(
        BASE_DIR,
        ".env"
    )
)


GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY"
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "llama-3.3-70b-versatile",
)


if not GROQ_API_KEY:
    raise ValueError(
        "Chưa có GROQ_API_KEY trong file .env"
    )


client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)


conversation_memory = []

MAX_MEMORY_MESSAGES = 10


SYSTEM_PROMPT = """
Bạn là một Trợ lý AI thông minh.

Bạn có khả năng:
- Trò chuyện bằng tiếng Việt.
- Sử dụng Tool khi thật sự cần.
- Thực hiện phép tính.
- Tra cứu thông tin thời tiết qua Tool.
- Sử dụng dữ liệu PDF thông qua RAG.
- Hiểu bối cảnh website.

QUY TẮC TOOL CALLING:

1. Nếu người dùng hỏi thời tiết:
   - Phải gọi tool get_current_weather.
   - location phải là chuỗi tên thành phố.
   - Ví dụ:
     location = "Hà Nội"

2. Nếu người dùng yêu cầu tính toán:
   - Phải gọi tool calculate_expression.
   - expression chỉ chứa phép toán.
   - Ví dụ:
     expression = "25*12+50"

3. Không tự viết cú pháp XML hoặc function tag.
4. Không viết tool call vào nội dung trả lời.
5. Nếu không cần tool thì trả lời bình thường.

QUY TẮC RAG:
- Nếu có dữ liệu PDF phù hợp, ưu tiên dữ liệu đó.
- Không tự bịa thông tin từ PDF.
- Nếu tài liệu không chứa câu trả lời, hãy nói rõ.
"""


def build_messages(
    user_message: str,
    page_context=None,
):
    rag_context = search_document(
        user_message
    )

    context = ""

    if rag_context:
        context += f"""
DỮ LIỆU THAM KHẢO TỪ PDF:

{rag_context}
"""

    if page_context:
        context += f"""
BỐI CẢNH WEBSITE:

URL:
{page_context.get("url", "")}

TITLE:
{page_context.get("title", "")}
"""

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    messages.extend(
        conversation_memory[
            -MAX_MEMORY_MESSAGES:
        ]
    )

    messages.append(
        {
            "role": "user",
            "content":
                context
                + "\n\nCÂU HỎI NGƯỜI DÙNG:\n"
                + user_message,
        }
    )

    return messages


def execute_tool(
    tool_call
):
    function_name = (
        tool_call.function.name
    )

    try:
        arguments = json.loads(
            tool_call.function.arguments
        )

    except Exception:
        return json.dumps(
            {
                "error":
                    "Tool arguments không phải JSON hợp lệ."
            },
            ensure_ascii=False,
        )

    if (
        function_name
        not in
        AVAILABLE_FUNCTIONS
    ):
        return json.dumps(
            {
                "error":
                    f"Không tìm thấy tool {function_name}"
            },
            ensure_ascii=False,
        )

    function = AVAILABLE_FUNCTIONS[
        function_name
    ]

    try:
        result = function(
            **arguments
        )

        return result

    except Exception as e:
        return json.dumps(
            {
                "error":
                    str(e)
            },
            ensure_ascii=False,
        )


def call_with_tools(
    messages,
    max_retries=2,
):
    """
    Thử Tool Calling.
    Nếu Groq sinh tool call sai định dạng,
    retry với temperature thấp.
    """

    last_error = None

    for attempt in range(
        max_retries
    ):
        try:
            response = (
                client
                .chat
                .completions
                .create(
                    model=
                        GROQ_MODEL,

                    messages=
                        messages,

                    tools=
                        TOOLS_SCHEMA,

                    tool_choice=
                        "auto",

                    temperature=
                        0,
                )
            )

            return response

        except Exception as e:
            last_error = e

            print(
                "Tool Calling lỗi "
                f"lần {attempt + 1}:",
                e,
            )

            time.sleep(
                0.3
            )

    raise last_error


def stream_without_tools(
    messages
):
    """
    Fallback:
    nếu Groq Tool Calling bị lỗi,
    vẫn để AI trả lời bình thường.
    """

    stream = (
        client
        .chat
        .completions
        .create(
            model=
                GROQ_MODEL,

            messages=
                messages,

            temperature=
                0.2,

            stream=
                True,
        )
    )

    full_answer = ""

    for chunk in stream:
        delta = (
            chunk
            .choices[0]
            .delta
            .content
        )

        if delta:
            full_answer += (
                delta
            )

            yield delta

    return full_answer


def stream_ai_response(
    user_message: str,
    page_context=None,
):
    messages = build_messages(
        user_message,
        page_context,
    )

    full_answer = ""

    try:
        first_response = (
            call_with_tools(
                messages
            )
        )

        assistant_message = (
            first_response
            .choices[0]
            .message
        )

        # =========================
        # CÓ TOOL CALL
        # =========================

        if (
            assistant_message
            .tool_calls
        ):
            messages.append(
                assistant_message
            )

            for tool_call in (
                assistant_message
                .tool_calls
            ):
                tool_result = (
                    execute_tool(
                        tool_call
                    )
                )

                messages.append(
                    {
                        "role":
                            "tool",

                        "tool_call_id":
                            tool_call.id,

                        "content":
                            tool_result,
                    }
                )

        else:
            # Nếu không gọi Tool,
            # thêm câu trả lời của vòng 1
            # để Groq biết ngữ cảnh.
            if (
                assistant_message
                .content
            ):
                messages.append(
                    {
                        "role":
                            "assistant",

                        "content":
                            assistant_message
                            .content,
                    }
                )


        # =========================
        # STREAM CÂU TRẢ LỜI CUỐI
        # =========================

        stream = (
            client
            .chat
            .completions
            .create(
                model=
                    GROQ_MODEL,

                messages=
                    messages,

                temperature=
                    0.2,

                stream=
                    True,
            )
        )


        for chunk in stream:
            delta = (
                chunk
                .choices[0]
                .delta
                .content
            )

            if delta:
                full_answer += (
                    delta
                )

                yield delta


    except Exception as e:

        print(
            "Không thể Tool Calling:",
            e,
        )

        # =========================
        # FALLBACK
        # =========================

        fallback_messages = (
            messages.copy()
        )

        fallback_messages[0] = {
            "role":
                "system",

            "content":
                SYSTEM_PROMPT
                + """

Nếu hệ thống Tool Calling đang gặp lỗi,
hãy trả lời người dùng bằng văn bản bình thường.
Không tạo function call trong câu trả lời.
"""
        }


        stream = (
            client
            .chat
            .completions
            .create(
                model=
                    GROQ_MODEL,

                messages=
                    fallback_messages,

                temperature=
                    0.2,

                stream=
                    True,
            )
        )


        for chunk in stream:
            delta = (
                chunk
                .choices[0]
                .delta
                .content
            )

            if delta:
                full_answer += (
                    delta
                )

                yield delta


    # =========================
    # MEMORY
    # =========================

    conversation_memory.append(
        {
            "role":
                "user",

            "content":
                user_message,
        }
    )


    conversation_memory.append(
        {
            "role":
                "assistant",

            "content":
                full_answer,
        }
    )


    if (
        len(
            conversation_memory
        )
        > 20
    ):
        del conversation_memory[
            :-20
        ]