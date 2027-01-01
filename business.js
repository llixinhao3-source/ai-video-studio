const presets = [
  {
    title: "新品展示",
    seconds: 2,
    lines: ["晨光系列", "一抹青绿", "探索新款"],
  },
  {
    title: "员工培训",
    seconds: 3,
    lines: ["会议室预约", "选择空闲时段", "填写会议主题", "确认预约通知"],
  },
  { title: "展览预告", seconds: 4, lines: ["城市记忆展", "周六来二楼东厅"] },
];

// Minimum readable scene length for the optional narration layout.
const minimumShotMs = 800;

// Local reference-video analysis. All time values in milliseconds.
const rhythmPolicy = {
  step: 100,
  max: 30000,
  min: minimumShotMs,
  threshold: 24,
  maxShots: 8,
};
