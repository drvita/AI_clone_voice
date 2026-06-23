import { NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://localhost:8000";

export async function DELETE(
  request: Request,
  { params }: { params: Promise<{ name: string }> }
) {
  try {
    const { name } = await params;
    
    // Forward DELETE call to internal API
    const res = await fetch(`${INTERNAL_API_URL}/voices/${encodeURIComponent(name)}`, {
      method: "DELETE",
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: any) {
    console.error("Error in DELETE /api/voices/[name] proxy:", err);
    return NextResponse.json(
      { detail: `Error de conexión con la API interna: ${err.message || err}` },
      { status: 502 }
    );
  }
}
