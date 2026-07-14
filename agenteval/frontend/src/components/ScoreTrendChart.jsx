import { LineChart, Line, ResponsiveContainer, YAxis, Tooltip } from "recharts";

export default function ScoreTrendChart({ trend }) {
  if (!trend || trend.length === 0) {
    return <div className="h-12 flex items-center text-xs text-mist-400 font-mono">no runs yet</div>;
  }
  const data = trend.map((p) => ({ ...p, score: p.mean_score }));
  return (
    <div className="h-12 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 4, right: 4, bottom: 4, left: 4 }}>
          <YAxis domain={[0, 10]} hide />
          <Tooltip
            contentStyle={{
              background: "#10151D",
              border: "1px solid #232B38",
              borderRadius: 6,
              fontSize: 12,
              fontFamily: "JetBrains Mono, monospace",
            }}
            labelFormatter={() => ""}
            formatter={(value, _name, item) => [value?.toFixed(2), item.payload.version_tag]}
          />
          <Line
            type="monotone"
            dataKey="score"
            stroke="#35D0BA"
            strokeWidth={2}
            dot={{ r: 2, fill: "#35D0BA" }}
            activeDot={{ r: 4 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
