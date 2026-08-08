(function () {

    const host =
        document.createElement(
            "div"
        );

    host.id =
        "ai-assistant-widget-root";

    document.body.appendChild(
        host
    );


    const shadow =
        host.attachShadow({
            mode: "open"
        });


    const style =
        document.createElement(
            "style"
        );


    style.textContent = `
        .chat-bubble {
            position: fixed;
            right: 24px;
            bottom: 24px;

            width: 60px;
            height: 60px;

            border-radius: 50%;

            display: flex;
            align-items: center;
            justify-content: center;

            background:
                linear-gradient(
                    135deg,
                    #6366f1,
                    #4f46e5
                );

            color: white;

            font-size: 28px;

            cursor: pointer;

            z-index: 999999;

            box-shadow:
                0 10px 25px
                rgba(
                    99,
                    102,
                    241,
                    0.5
                );
        }


        .chat-window {
            position: fixed;

            right: 24px;
            bottom: 96px;

            width: 380px;
            height: 520px;

            display: none;
            flex-direction: column;

            background:
                #0f172a;

            color: white;

            border-radius:
                16px;

            overflow: hidden;

            z-index: 999999;

            box-shadow:
                0 20px 40px
                rgba(
                    0,
                    0,
                    0,
                    0.4
                );

            font-family:
                "Segoe UI",
                Arial,
                sans-serif;
        }


        .chat-window.open {
            display: flex;
        }


        .header {
            background:
                #1e293b;

            padding:
                14px 18px;

            display: flex;

            justify-content:
                space-between;

            align-items:
                center;

            font-weight:
                bold;
        }


        .close-btn {
            cursor: pointer;
        }


        .body {
            flex: 1;

            overflow-y: auto;

            padding: 16px;

            display: flex;

            flex-direction:
                column;

            gap: 12px;
        }


        .msg {
            max-width:
                80%;

            padding:
                10px 14px;

            border-radius:
                12px;

            font-size:
                14px;

            line-height:
                1.5;

            white-space:
                pre-wrap;
        }


        .msg.user {
            align-self:
                flex-end;

            background:
                #4f46e5;
        }


        .msg.assistant {
            align-self:
                flex-start;

            background:
                #334155;
        }


        .footer {
            padding: 12px;

            background:
                #1e293b;

            display: flex;

            gap: 8px;
        }


        .footer input {
            flex: 1;

            background:
                #0f172a;

            border:
                1px solid
                #475569;

            border-radius:
                8px;

            padding:
                8px 12px;

            color: white;

            outline: none;
        }


        .footer button {
            background:
                #6366f1;

            color: white;

            border: none;

            border-radius:
                8px;

            padding:
                8px 14px;

            cursor: pointer;
        }
    `;


    shadow.appendChild(
        style
    );


    const widgetContainer =
        document.createElement(
            "div"
        );


    widgetContainer.innerHTML = `
        <div
            class="chat-bubble"
            id="toggleBtn"
        >
            🤖
        </div>

        <div
            class="chat-window"
            id="chatWin"
        >

            <div class="header">

                <span>
                    ✨ Groq AI Assistant
                </span>

                <span
                    class="close-btn"
                    id="closeBtn"
                >
                    ✖
                </span>

            </div>


            <div
                class="body"
                id="msgContainer"
            >

                <div
                    class="msg assistant"
                >
                    Xin chào!
                    Tôi có thể giúp gì
                    cho bạn trên trang web này?
                </div>

            </div>


            <div class="footer">

                <input
                    type="text"
                    id="widgetInput"
                    placeholder="Hỏi AI..."
                >

                <button
                    id="widgetSendBtn"
                >
                    Gửi
                </button>

            </div>

        </div>
    `;


    shadow.appendChild(
        widgetContainer
    );


    const toggleBtn =
        shadow.getElementById(
            "toggleBtn"
        );

    const closeBtn =
        shadow.getElementById(
            "closeBtn"
        );

    const chatWin =
        shadow.getElementById(
            "chatWin"
        );

    const inputEl =
        shadow.getElementById(
            "widgetInput"
        );

    const sendBtn =
        shadow.getElementById(
            "widgetSendBtn"
        );

    const msgContainer =
        shadow.getElementById(
            "msgContainer"
        );


    toggleBtn.onclick =
        () => {
            chatWin
                .classList
                .toggle(
                    "open"
                );
        };


    closeBtn.onclick =
        () => {
            chatWin
                .classList
                .remove(
                    "open"
                );
        };


    function appendWidgetMsg(
        role,
        text
    ) {

        const msgDiv =
            document.createElement(
                "div"
            );

        msgDiv.className =
            `msg ${role}`;

        msgDiv.textContent =
            text;

        msgContainer.appendChild(
            msgDiv
        );

        msgContainer.scrollTop =
            msgContainer.scrollHeight;

        return msgDiv;
    }


    async function handleSend() {

        const text =
            inputEl.value.trim();

        if (!text) {
            return;
        }


        appendWidgetMsg(
            "user",
            text
        );


        inputEl.value = "";


        const aiMsgEl =
            appendWidgetMsg(
                "assistant",
                "🤖 Đang suy nghĩ..."
            );


        const pageContext = {
            url:
                window.location.href,

            title:
                document.title
        };


        try {

            const res =
                await fetch(
                    "http://127.0.0.1:8000/api/chat",
                    {
                        method:
                            "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body:
                            JSON.stringify(
                                {
                                    message:
                                        text,

                                    page_context:
                                        pageContext
                                }
                            )
                    }
                );


            const reader =
                res.body.getReader();


            const decoder =
                new TextDecoder();


            let buffer = "";
            let fullText = "";


            aiMsgEl.textContent =
                "";


            while (true) {

                const {
                    value,
                    done
                } =
                    await reader.read();


                if (done) {
                    break;
                }


                buffer +=
                    decoder.decode(
                        value,
                        {
                            stream: true
                        }
                    );


                const events =
                    buffer.split(
                        "\n\n"
                    );


                buffer =
                    events.pop();


                for (
                    const event
                    of events
                ) {

                    if (
                        !event.startsWith(
                            "data: "
                        )
                    ) {
                        continue;
                    }


                    const jsonStr =
                        event
                            .replace(
                                "data: ",
                                ""
                            )
                            .trim();


                    if (
                        jsonStr ===
                        "[DONE]"
                    ) {
                        continue;
                    }


                    try {

                        const data =
                            JSON.parse(
                                jsonStr
                            );


                        if (
                            data.type ===
                            "text_delta"
                        ) {

                            fullText +=
                                data.content;

                            aiMsgEl
                                .textContent =
                                fullText;
                        }


                        if (
                            data.type ===
                            "error"
                        ) {

                            aiMsgEl
                                .textContent =
                                "❌ "
                                + data.content;
                        }


                    } catch (
                        error
                    ) {

                        console.error(
                            error
                        );

                    }
                }
            }


        } catch (
            error
        ) {

            aiMsgEl.textContent =
                "❌ Lỗi kết nối AI Server!";

        }
    }


    sendBtn.onclick =
        handleSend;


    inputEl.addEventListener(
        "keydown",
        function (event) {

            if (
                event.key ===
                "Enter"
            ) {

                handleSend();

            }
        }
    );

})();