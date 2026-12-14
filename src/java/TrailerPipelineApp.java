import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Объектно-ориентированная реализация модуля автоматизации
 * производства игровых трейлеров (этап 4 учебной практики).
 */
public class TrailerPipelineApp {

    enum GateStatus {
        PENDING, IN_PROGRESS, APPROVED
    }

    enum RiskLevel {
        HIGH(0), MEDIUM(1), LOW(2);

        private final int rank;

        RiskLevel(int rank) {
            this.rank = rank;
        }

        public int getRank() {
            return rank;
        }
    }

    interface Validatable {
        ValidationResult validate(PlatformProfile profile);
    }

    interface Prioritizable {
        RiskLevel evaluateRisk(LocalDate currentDate);
        long getDaysLeft(LocalDate currentDate);
        long getBudgetRub();
    }

    static final class PlatformProfile {
        private final String name;
        private final int minWidth;
        private final int minHeight;
        private final Set<Integer> allowedFps;
        private final int minBitrateKbps;
        private final Set<String> videoCodecs;
        private final Set<String> audioCodecs;
        private final double minLufs;
        private final double maxLufs;
        private final double maxTruePeakDb;
        private final int maxDurationSec;

        public PlatformProfile(
                String name, int minWidth, int minHeight,
                Set<Integer> allowedFps, int minBitrateKbps,
                Set<String> videoCodecs, Set<String> audioCodecs,
                double minLufs, double maxLufs,
                double maxTruePeakDb, int maxDurationSec) {
            this.name = name;
            this.minWidth = minWidth;
            this.minHeight = minHeight;
            this.allowedFps = Set.copyOf(allowedFps);
            this.minBitrateKbps = minBitrateKbps;
            this.videoCodecs = Set.copyOf(videoCodecs);
            this.audioCodecs = Set.copyOf(audioCodecs);
            this.minLufs = minLufs;
            this.maxLufs = maxLufs;
            this.maxTruePeakDb = maxTruePeakDb;
            this.maxDurationSec = maxDurationSec;
        }

        public String getName() { return name; }
        public int getMinWidth() { return minWidth; }
        public int getMinHeight() { return minHeight; }
        public Set<Integer> getAllowedFps() { return allowedFps; }
        public int getMinBitrateKbps() { return minBitrateKbps; }
        public Set<String> getVideoCodecs() { return videoCodecs; }
        public Set<String> getAudioCodecs() { return audioCodecs; }
        public double getMinLufs() { return minLufs; }
        public double getMaxLufs() { return maxLufs; }
        public double getMaxTruePeakDb() { return maxTruePeakDb; }
        public int getMaxDurationSec() { return maxDurationSec; }
    }

    static final class ValidationResult {
        private final String artifactId;
        private final String platform;
        private final List<String> errors;

        public ValidationResult(String artifactId, String platform, List<String> errors) {
            this.artifactId = artifactId;
            this.platform = platform;
            this.errors = Collections.unmodifiableList(new ArrayList<>(errors));
        }

        public String getArtifactId() { return artifactId; }
        public String getPlatform() { return platform; }
        public boolean isPassed() { return errors.isEmpty(); }
        public List<String> getErrors() { return errors; }
    }

    abstract static class MediaArtifact implements Validatable {
        private final String artifactId;
        private final String platformName;
        private final int durationSec;

        protected MediaArtifact(String artifactId, String platformName, int durationSec) {
            this.artifactId = artifactId;
            this.platformName = platformName;
            this.durationSec = durationSec;
        }

        public String getArtifactId() { return artifactId; }
        public String getPlatformName() { return platformName; }
        public int getDurationSec() { return durationSec; }

        protected List<String> validateBase(PlatformProfile profile) {
            List<String> errors = new ArrayList<>();
            if (durationSec > profile.getMaxDurationSec()) {
                errors.add("Длительность " + durationSec
                        + " с превышает лимит " + profile.getMaxDurationSec() + " с");
            }
            return errors;
        }
    }

    static class VideoTrailerArtifact extends MediaArtifact {
        private final int width;
        private final int height;
        private final int fps;
        private final int bitrateKbps;
        private final String videoCodec;
        private final String audioCodec;
        private final double lufs;
        private final double truePeakDb;

        public VideoTrailerArtifact(
                String artifactId, String platformName,
                int width, int height, int fps, int bitrateKbps,
                String videoCodec, String audioCodec,
                double lufs, double truePeakDb, int durationSec) {
            super(artifactId, platformName, durationSec);
            this.width = width;
            this.height = height;
            this.fps = fps;
            this.bitrateKbps = bitrateKbps;
            this.videoCodec = videoCodec;
            this.audioCodec = audioCodec;
            this.lufs = lufs;
            this.truePeakDb = truePeakDb;
        }

        public int getWidth() { return width; }
        public int getHeight() { return height; }

        @Override
        public ValidationResult validate(PlatformProfile profile) {
            List<String> errors = validateBase(profile);
            if (width < profile.getMinWidth() || height < profile.getMinHeight()) {
                errors.add("Разрешение " + width + "x" + height
                        + " ниже " + profile.getMinWidth() + "x" + profile.getMinHeight());
            }
            if (!profile.getAllowedFps().contains(fps)) {
                errors.add("Недопустимая частота кадров: " + fps + " fps");
            }
            if (bitrateKbps < profile.getMinBitrateKbps()) {
                errors.add("Битрейт " + bitrateKbps
                        + " кбит/с ниже " + profile.getMinBitrateKbps() + " кбит/с");
            }
            if (!profile.getVideoCodecs().contains(videoCodec)) {
                errors.add("Неподдерживаемый видеокодек: " + videoCodec);
            }
            if (!profile.getAudioCodecs().contains(audioCodec)) {
                errors.add("Неподдерживаемый аудиокодек: " + audioCodec);
            }
            if (lufs < profile.getMinLufs() || lufs > profile.getMaxLufs()) {
                errors.add("Громкость " + lufs + " LUFS вне диапазона ["
                        + profile.getMinLufs() + "; " + profile.getMaxLufs() + "] LUFS");
            }
            if (truePeakDb > profile.getMaxTruePeakDb()) {
                errors.add("Истинный пик " + truePeakDb
                        + " дБТР превышает " + profile.getMaxTruePeakDb() + " дБТР");
            }
            return new ValidationResult(getArtifactId(), getPlatformName(), errors);
        }
    }

    static final class VerticalPromoArtifact extends VideoTrailerArtifact {
        public VerticalPromoArtifact(
                String artifactId, String platformName,
                int width, int height, int fps, int bitrateKbps,
                String videoCodec, String audioCodec,
                double lufs, double truePeakDb, int durationSec) {
            super(artifactId, platformName, width, height, fps, bitrateKbps,
                    videoCodec, audioCodec, lufs, truePeakDb, durationSec);
        }

        @Override
        public ValidationResult validate(PlatformProfile profile) {
            ValidationResult base = super.validate(profile);
            List<String> errors = new ArrayList<>(base.getErrors());
            if (getHeight() <= getWidth()) {
                errors.add("Для вертикального промо ожидается ориентация 9:16 (height > width)");
            }
            return new ValidationResult(getArtifactId(), getPlatformName(), errors);
        }
    }

    static final class ApprovalGate {
        private final int gateNumber;
        private final LocalDate plannedDate;
        private final int revisionCount;
        private final GateStatus status;

        public ApprovalGate(int gateNumber, LocalDate plannedDate,
                            int revisionCount, GateStatus status) {
            this.gateNumber = gateNumber;
            this.plannedDate = plannedDate;
            this.revisionCount = revisionCount;
            this.status = status;
        }

        public int getGateNumber() { return gateNumber; }
        public int getRevisionCount() { return revisionCount; }
        public boolean isApproved() { return status == GateStatus.APPROVED; }
        public boolean isOverdue(LocalDate currentDate) {
            return !isApproved() && plannedDate.isBefore(currentDate);
        }
    }

    static final class TrailerOrder implements Prioritizable {
        private final String trailerId;
        private final String title;
        private final LocalDate deadlineDate;
        private final long budgetRub;
        private final List<ApprovalGate> gates;

        public TrailerOrder(String trailerId, String title,
                            LocalDate deadlineDate, long budgetRub,
                            List<ApprovalGate> gates) {
            this.trailerId = trailerId;
            this.title = title;
            this.deadlineDate = deadlineDate;
            this.budgetRub = budgetRub;
            this.gates = Collections.unmodifiableList(new ArrayList<>(gates));
        }

        public String getTrailerId() { return trailerId; }
        public String getTitle() { return title; }
        @Override
        public long getBudgetRub() { return budgetRub; }

        public double calculateProgressPct() {
            if (gates.isEmpty()) {
                return 0.0;
            }
            long approved = gates.stream().filter(ApprovalGate::isApproved).count();
            return Math.round((approved * 1000.0) / gates.size()) / 10.0;
        }

        public int countOverdueGates(LocalDate currentDate) {
            int count = 0;
            for (ApprovalGate gate : gates) {
                if (gate.isOverdue(currentDate)) {
                    count++;
                }
            }
            return count;
        }

        public int countTotalRevisions() {
            int total = 0;
            for (ApprovalGate gate : gates) {
                total += gate.getRevisionCount();
            }
            return total;
        }

        @Override
        public long getDaysLeft(LocalDate currentDate) {
            return ChronoUnit.DAYS.between(currentDate, deadlineDate);
        }

        @Override
        public RiskLevel evaluateRisk(LocalDate currentDate) {
            int overdue = countOverdueGates(currentDate);
            long daysLeft = getDaysLeft(currentDate);
            int revisions = countTotalRevisions();
            if (overdue > 0 || daysLeft < 3) {
                return RiskLevel.HIGH;
            }
            if (revisions >= 4 || daysLeft <= 7) {
                return RiskLevel.MEDIUM;
            }
            return RiskLevel.LOW;
        }
    }

    static final class PipelineService {
        private final Map<String, PlatformProfile> profiles = new HashMap<>();

        public void registerProfile(PlatformProfile profile) {
            profiles.put(profile.getName(), profile);
        }

        public ValidationResult validateArtifact(MediaArtifact artifact) {
            PlatformProfile profile = profiles.get(artifact.getPlatformName());
            if (profile == null) {
                return new ValidationResult(
                        artifact.getArtifactId(),
                        artifact.getPlatformName(),
                        List.of("Неизвестный профиль площадки: " + artifact.getPlatformName())
                );
            }
            return artifact.validate(profile);
        }

        public List<TrailerOrder> prioritizeOrders(
                List<TrailerOrder> orders, LocalDate currentDate, RiskLevel minRisk) {
            List<TrailerOrder> result = new ArrayList<>();
            for (TrailerOrder order : orders) {
                RiskLevel level = order.evaluateRisk(currentDate);
                if (minRisk == null || level.getRank() <= minRisk.getRank()) {
                    result.add(order);
                }
            }
            result.sort(Comparator
                    .comparingInt((TrailerOrder o) -> o.evaluateRisk(currentDate).getRank())
                    .thenComparingLong(o -> o.getDaysLeft(currentDate))
                    .thenComparing(Comparator.comparingLong(TrailerOrder::getBudgetRub).reversed()));
            return result;
        }
    }

    private static PipelineService createDefaultService() {
        PipelineService service = new PipelineService();
        service.registerProfile(new PlatformProfile(
                "Steam", 1920, 1080, Set.of(30, 60), 5000,
                Set.of("H.264", "H.265"), Set.of("AAC"),
                -16.0, -14.0, -1.0, 180));
        service.registerProfile(new PlatformProfile(
                "VK Play", 1920, 1080, Set.of(30, 60), 8000,
                Set.of("H.264", "H.265"), Set.of("AAC"),
                -16.0, -14.0, -1.0, 300));
        service.registerProfile(new PlatformProfile(
                "YouTube", 1920, 1080, Set.of(30, 60), 8000,
                Set.of("H.264", "H.265", "VP9", "AV1"), Set.of("AAC", "PCM"),
                -15.0, -13.0, -1.0, 600));
        service.registerProfile(new PlatformProfile(
                "Social_9x16", 1080, 1920, Set.of(30, 60), 5000,
                Set.of("H.264"), Set.of("AAC"),
                -16.0, -14.0, -1.0, 30));
        return service;
    }

    public static void main(String[] args) {
        PipelineService service = createDefaultService();

        List<MediaArtifact> artifacts = List.of(
                new VideoTrailerArtifact("ART-101", "Steam",
                        1920, 1080, 60, 12000, "H.264", "AAC", -14.5, -1.2, 95),
                new VideoTrailerArtifact("ART-102", "VK Play",
                        1280, 720, 25, 4200, "H.264", "AAC", -11.0, -0.3, 110),
                new VerticalPromoArtifact("ART-103", "Social_9x16",
                        1080, 1920, 30, 6500, "H.264", "AAC", -15.0, -1.5, 28)
        );

        System.out.println("=== Проверка видеоартефактов (Java ООП) ===");
        for (MediaArtifact art : artifacts) {
            ValidationResult res = service.validateArtifact(art);
            System.out.println(res.getArtifactId() + " [" + res.getPlatform() + "]: "
                    + (res.isPassed() ? "OK" : "FAIL"));
            for (String err : res.getErrors()) {
                System.out.println("  - " + err);
            }
        }

        LocalDate today = LocalDate.of(2026, 10, 20);
        List<TrailerOrder> orders = List.of(
                new TrailerOrder("TR-01", "Cyber Frontier (Gameplay)",
                        LocalDate.of(2026, 10, 25), 450000L, List.of(
                        new ApprovalGate(1, LocalDate.of(2026, 10, 2), 0, GateStatus.APPROVED),
                        new ApprovalGate(2, LocalDate.of(2026, 10, 8), 1, GateStatus.APPROVED),
                        new ApprovalGate(3, LocalDate.of(2026, 10, 15), 2, GateStatus.IN_PROGRESS),
                        new ApprovalGate(4, LocalDate.of(2026, 10, 21), 0, GateStatus.PENDING),
                        new ApprovalGate(5, LocalDate.of(2026, 10, 24), 0, GateStatus.PENDING)
                )),
                new TrailerOrder("TR-02", "Nordic Echoes (Teaser)",
                        LocalDate.of(2026, 11, 5), 280000L, List.of(
                        new ApprovalGate(1, LocalDate.of(2026, 10, 10), 0, GateStatus.APPROVED),
                        new ApprovalGate(2, LocalDate.of(2026, 10, 18), 1, GateStatus.APPROVED),
                        new ApprovalGate(3, LocalDate.of(2026, 10, 26), 0, GateStatus.IN_PROGRESS),
                        new ApprovalGate(4, LocalDate.of(2026, 10, 31), 0, GateStatus.PENDING),
                        new ApprovalGate(5, LocalDate.of(2026, 11, 4), 0, GateStatus.PENDING)
                )),
                new TrailerOrder("TR-03", "Iron Bastion (DLC Update)",
                        LocalDate.of(2026, 10, 26), 620000L, List.of(
                        new ApprovalGate(1, LocalDate.of(2026, 10, 1), 1, GateStatus.APPROVED),
                        new ApprovalGate(2, LocalDate.of(2026, 10, 7), 2, GateStatus.APPROVED),
                        new ApprovalGate(3, LocalDate.of(2026, 10, 14), 2, GateStatus.APPROVED),
                        new ApprovalGate(4, LocalDate.of(2026, 10, 22), 0, GateStatus.IN_PROGRESS),
                        new ApprovalGate(5, LocalDate.of(2026, 10, 25), 0, GateStatus.PENDING)
                ))
        );

        System.out.println("\n=== Приоритизация проектов (Java ООП) ===");
        for (TrailerOrder o : service.prioritizeOrders(orders, today, null)) {
            System.out.println(o.getTrailerId() + " | " + o.getTitle()
                    + " | Готовность: " + o.calculateProgressPct() + "%"
                    + " | Просрочено ТС: " + o.countOverdueGates(today)
                    + " | До дедлайна: " + o.getDaysLeft(today) + " дн."
                    + " | Риск: " + o.evaluateRisk(today));
        }
    }
}
