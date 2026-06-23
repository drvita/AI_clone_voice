import { NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://localhost:8000";

export async function GET() {
  try {
    const res = await fetch(`${INTERNAL_API_URL}/voices`, {
      cache: "no-store",
    });
    if (!res.ok) {
      const errorData = await res.json();
      return NextResponse.json(errorData, { status: res.status });
    }
    const data = await res.json();
    return NextResponse.json(data);
  } catch (err: any) {
    console.error("Error in GET /api/voices proxy:", err);
    return NextResponse.json(
      { detail: `Error de conexión con la API interna: ${err.message || err}` },
      { status: 502 }
    );
  }
}

export async function POST(request: Request) {
  try {
    const { searchParams } = new URL(request.url);
    const name = searchParams.get("name");

    if (!name) {
      return NextResponse.json({ detail: "Falta el parámetro 'name'" }, { status: 400 });
    }

    const formData = await request.formData();

    // Forward multipart form data to the internal API
    const res = await fetch(`${INTERNAL_API_URL}/voices/clone?name=${encodeURIComponent(name)}`, {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: any) {
    console.error("Error in POST /api/voices proxy:", err);
    return NextResponse.json(
      { detail: `Error de conexión con la API interna: ${err.message || err}` },
      { status: 502 }
    );
  }
}
