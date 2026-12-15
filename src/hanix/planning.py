"""Read-only enrollment and installation planning."""

from dataclasses import dataclass
from typing import Literal

from hanix.enrollment import EnrollmentPlan, EnrollmentPlanner, EnrollmentRequest
from hanix.hardware import DiskFact


class PlanningError(ValueError):
    """Identify an installation plan that is unsafe to present as executable."""


@dataclass(frozen=True)
class InstallationRequest:
    """Describe the operator-approved facts needed for an install plan."""

    enrollment: EnrollmentRequest
    mode: Literal["fresh", "existing"]
    selected_disk: str
    discovered_disks: tuple[DiskFact, ...]
    mounted_paths: tuple[str, ...]
    profile_known: bool
    backup_acknowledged: bool
    generated_declaration: str


@dataclass(frozen=True)
class InstallationPlan:
    """Present exact target facts without performing installation or publication."""

    enrollment: EnrollmentPlan
    mode: str
    selected_disk: str
    current_mounts: tuple[str, ...]
    generated_declaration: str
    destructive: bool
    confirmation_required: bool

    def as_dict(self) -> dict[str, object]:
        """Return a reviewable, non-executable plan representation."""
        return {
            "enrollment": self.enrollment.as_dict(),
            "mode": self.mode,
            "selected_disk": self.selected_disk,
            "current_mounts": list(self.current_mounts),
            "generated_declaration": self.generated_declaration,
            "destructive": self.destructive,
            "confirmation_required": self.confirmation_required,
        }


class InstallationPlanner:
    """Validate installation prerequisites and construct a read-only plan."""

    def __init__(self, enrollment_planner: EnrollmentPlanner) -> None:
        """Store the typed enrollment validator used at the trust boundary."""
        self._enrollment_planner = enrollment_planner

    def plan(self, request: InstallationRequest) -> InstallationPlan:
        """Return a plan only when target and prerequisite facts are unambiguous."""
        enrollment = self._enrollment_planner.plan(request.enrollment)
        self._validate(request)
        return InstallationPlan(
            enrollment=enrollment,
            mode=request.mode,
            selected_disk=request.selected_disk,
            current_mounts=request.mounted_paths,
            generated_declaration=request.generated_declaration,
            destructive=request.mode == "fresh",
            confirmation_required=request.mode == "fresh",
        )

    def _validate(self, request: InstallationRequest) -> None:
        """Reject ambiguous, mounted, unknown, or unacknowledged targets."""
        if request.mode not in {"fresh", "existing"}:
            raise PlanningError("installation mode must be fresh or existing")
        candidates = [
            disk
            for disk in request.discovered_disks
            if disk.path == request.selected_disk
        ]
        if len(candidates) != 1:
            raise PlanningError("selected disk must match exactly one discovered disk")
        if request.selected_disk in request.mounted_paths or candidates[0].mounts:
            raise PlanningError("selected disk or one of its partitions is mounted")
        if not candidates[0].serial:
            raise PlanningError("selected disk must have an unambiguous serial")
        if not request.profile_known:
            raise PlanningError("hardware profile is not known")
        if request.mode == "fresh" and not request.backup_acknowledged:
            raise PlanningError("fresh installation requires backup acknowledgement")
        if not request.generated_declaration.strip():
            raise PlanningError("generated node declaration is required for review")
