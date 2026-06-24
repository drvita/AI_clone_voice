import { NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://localhost:8000";

export async function GET() {
  try {
    const res = await fetch(`${INTERNAL_API_URL}/voices/languages`, {
      cache: "no-store",
    });
    if (!res.ok) {
      const errorData = await res.json();
      return NextResponse.json(errorData, { status: res.status });
    }
    const data = await res.json();
    return NextResponse.json(data);
  } catch (err: any) {
    console.error("Error in GET /api/voices/languages proxy:", err);
    return NextResponse.json(
      { detail: `Error de conexión con la API interna: ${err.message || err}` },
      { status: 502 }
    );
  }
}
