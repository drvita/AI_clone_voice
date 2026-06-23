import { NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://localhost:8000";

export async function POST(request: Request) {
  try {
    const formData = await request.formData();

    // Forward the TTS synthesis multipart form data to the internal API
    const res = await fetch(`${INTERNAL_API_URL}/voices/tts`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const errorData = await res.json();
      return NextResponse.json(errorData, { status: res.status });
    }

    // Retrieve the audio binary payload
    const audioBuffer = await res.arrayBuffer();

    // Stream the binary file back to the browser with proper audio headers
    return new Response(audioBuffer, {
      status: 200,
      headers: {
        "Content-Type": "audio/wav",
        "Content-Disposition": res.headers.get("Content-Disposition") || "attachment; filename=synthesized_voice.wav",
      },
    });
  } catch (err: any) {
    console.error("Error in POST /api/voices/tts proxy:", err);
    return NextResponse.json(
      { detail: `Error de conexión con la API interna: ${err.message || err}` },
      { status: 502 }
    );
  }
}
