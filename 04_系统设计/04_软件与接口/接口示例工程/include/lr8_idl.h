// ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
// LR-8 扫地机器人 · 模块接口 C++ 头（嵌入式对接参考）
// 与 idl/lr8_messages.proto 等价；无 protobuf 依赖时可直接用本结构体
// 规则：字段只增不删；Header 必含；时间单位统一 ns
#ifndef LR8_IDL_H
#define LR8_IDL_H

#include <cstdint>
#include <cstring>

namespace lr8 {

// ===== 统一消息头 =====
struct Header {
    char topic[32];
    uint32_t version;
    uint64_t seq;
    uint64_t timestamp_ns;
    char source[24];
    uint8_t trace_id[16];   // 脱敏链路 ID，不含图像/人脸
};

inline Header make_header(const char* topic, uint32_t ver, uint64_t seq,
                          uint64_t ts, const char* src) {
    Header h{};
    std::strncpy(h.topic, topic, sizeof(h.topic) - 1);
    h.version = ver;
    h.seq = seq;
    h.timestamp_ns = ts;
    std::strncpy(h.source, src, sizeof(h.source) - 1);
    return h;
}

// ===== sensor.scan v1 =====
struct ScanMsg {
    Header header;
    float ranges[512];
    uint16_t range_count;
    float angle_min;
    float angle_increment;
    float range_max;
};

// ===== sensor.frame v1 =====
struct FrameMsg {
    Header header;
    uint32_t width;
    uint32_t height;
    uint8_t* rgb_jpeg;      // 端侧处理即丢弃，禁止上云/落盘
    uint16_t rgb_len;
    int16_t* depth;
    uint64_t capture_ts_ns; // 硬件触发时间戳，时间同步用
};

// ===== perception.obstacles v2 =====
enum ObstacleClass : uint8_t {
    UNKNOWN = 0, CABLE = 1, SHOE = 2, PET_WASTE = 3,
    FURNITURE = 4, THIN_CARPET = 5, CLIFF = 6
};

struct Obstacle {
    ObstacleClass cls;
    float confidence;       // <0.6 触发 degraded
    float distance_m;
    float bearing_rad;
    bool crossable;
    float cost;             // 注入规划器的软约束代价
};

struct ObstaclesMsg {
    Header header;
    Obstacle obstacles[32];
    uint16_t obstacle_count;
    bool degraded;          // true=低置信度/重定位态，已回退纯几何避障
    float pose_confidence;
};

// ===== localization.pose v1 =====
enum LocQuality : uint8_t { GOOD = 0, DEGRADED = 1, LOST = 2 };
struct PoseMsg {
    Header header;
    float x, y, theta;
    uint32_t floor_id;
    LocQuality quality;
};

// ===== plan.cmd_vel v1 =====
enum VelMode : uint8_t { AUTO = 0, AVOID = 1, RELOCATE = 2, RECOVERY = 3, STOP = 4 };
struct CmdVelMsg {
    Header header;
    float linear;
    float angular;
    VelMode mode;
    uint64_t deadline_ns;   // 超时 L1 停机，防"原地转圈"
};

// ===== app.map_data v2（脱敏）=====
struct RoomInfo {
    uint32_t id;
    char label[24];
    char floor_type[16];
    bool no_mop;            // 地暖房禁水
};
struct MapDataMsg {
    Header header;
    uint32_t floor_id;
    uint8_t* map_npz;
    uint32_t map_len;
    RoomInfo rooms[16];
    uint16_t room_count;
};

// ===== ota.status v1 =====
enum OtaPhase : uint8_t {
    OTA_IDLE = 0, DOWNLOADING = 1, VERIFYING = 2,
    STAGED = 3, ROLLBACK = 4, APPLIED = 5
};
struct OtaStatusMsg {
    Header header;
    char version[32];
    OtaPhase phase;
    char slot;              // 'A' / 'B' 活动分区
    uint32_t rollback_count;
    float canary_ratio;     // 灰度比例
};

// ===== 主题常量（与 proto 契约一致）=====
namespace topic {
    constexpr const char* SCAN       = "sensor.scan";
    constexpr const char* FRAME      = "sensor.frame";
    constexpr const char* OBSTACLES  = "perception.obstacles";
    constexpr const char* POSE       = "localization.pose";
    constexpr const char* CMD_VEL    = "plan.cmd_vel";
    constexpr const char* MAP_DATA   = "app.map_data";
    constexpr const char* OTA_STATUS = "ota.status";
    constexpr const char* OBSTACLES_DEGRADED = "perception.obstacles.degraded"; // 低置信度兜底
}

} // namespace lr8
#endif // LR8_IDL_H
