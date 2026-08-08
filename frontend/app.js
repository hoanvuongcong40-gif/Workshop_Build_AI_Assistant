const messages =
    document.getElementById("messages");

const input =
    document.getElementById("messageInput");

const sendButton =
    document.getElementById("sendButton");


function addMessage(role, text) {

    const element =
        document.createElement("div");

    element.className =
        `message ${role}`;

    element.textContent =
        text;

    messages.appendChild(
        element
    );

    messages.scrollTop =
        messages.scrollHeight;

    return element;
}


async function sendMessage() {

    const text =
        input.value.trim();

    if (!text) {
        return;
    }


    addMessage(
        "user",
        text
    );


    input.value = "";
    input.disabled = true;
    sendButton.disabled = true;


    const aiMessage =
        addMessage(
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

        const response =
            await fetch(
                "/api/chat",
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


        if (!response.ok) {
            throw new Error(
                `HTTP ${response.status}`
            );
        }


        const reader =
            response.body.getReader();


        const decoder =
            new TextDecoder();


        let buffer = "";
        let fullText = "";


        aiMessage.textContent =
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


                const dataString =
                    event
                        .replace(
                            "data: ",
                            ""
                        )
                        .trim();


                if (
                    dataString ===
                    "[DONE]"
                ) {
                    continue;
                }


                try {

                    const data =
                        JSON.parse(
                            dataString
                        );


                    if (
                        data.type ===
                        "text_delta"
                    ) {

                        fullText +=
                            data.content;

                        aiMessage
                            .textContent =
                            fullText;
                    }


                    if (
                        data.type ===
                        "error"
                    ) {

                        aiMessage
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


            messages.scrollTop =
                messages.scrollHeight;
        }


    } catch (error) {

        aiMessage.textContent =
            "❌ Không thể kết nối tới AI Server.";

        console.error(
            error
        );


    } finally {

        input.disabled =
            false;

        sendButton.disabled =
            false;

        input.focus();
    }
}


sendButton.addEventListener(
    "click",
    sendMessage
);


input.addEventListener(
    "keydown",
    function (event) {

        if (
            event.key ===
            "Enter"
        ) {

            sendMessage();

        }
    }
);