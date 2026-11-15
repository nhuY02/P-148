import { mapTileResponse } from "@/lib/map-tiles";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request, context: { params: Promise<{ z: string; x: string; y: string }> }) {
  return mapTileResponse(request, await context.params);
}
