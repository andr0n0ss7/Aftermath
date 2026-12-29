// Aftermath — the first-person investigator: movement, flashlight, crouch, targeting, and the greybox tool keys.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AMInvestigator.generated.h"

class UCameraComponent;
class USpotLightComponent;
class UInputAction;
class UInputMappingContext;
class AAMEvidenceActor;
class UAMCaseSubsystem;
struct FInputActionValue;

UCLASS()
class AFTERMATHCORE_API AAMInvestigator : public ACharacter
{
	GENERATED_BODY()

public:
	AAMInvestigator();

	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USpotLightComponent> Flashlight;

	/** Trace under the crosshair this frame. */
	UPROPERTY(BlueprintReadOnly) TObjectPtr<AAMEvidenceActor> Focused;
	/** Trace the tool keys act on (last one inspected). */
	UPROPERTY(BlueprintReadOnly) TObjectPtr<AAMEvidenceActor> Selected;
	UPROPERTY(BlueprintReadOnly) bool bReportOpen = false;

	UPROPERTY(EditAnywhere, Category = "Investigator") float ReachCm = 260.f;
	// Tune these in BP_Investigator (Class Defaults). They overwrite the matching settings on the movement and
	// Flashlight components, so changing those components directly has no effect.
	UPROPERTY(EditAnywhere, Category = "Investigator|Movement", meta = (ClampMin = "0", ForceUnits = "cm/s")) float WalkSpeed = 150.f;
	UPROPERTY(EditAnywhere, Category = "Investigator|Movement", meta = (ClampMin = "0", ForceUnits = "cm/s")) float CrouchSpeed = 75.f;
	/** Speed while Shift is held. */
	UPROPERTY(EditAnywhere, Category = "Investigator|Movement", meta = (ClampMin = "0", ForceUnits = "cm/s")) float FastSpeed = 260.f;
	/** Lumens. */
	UPROPERTY(EditAnywhere, Category = "Investigator|Flashlight", meta = (ClampMin = "0", ForceUnits = "lm")) float FlashlightIntensity = 700.f;
	/** Half-angle of the full-brightness centre. Never wider than the outer cone. */
	UPROPERTY(EditAnywhere, Category = "Investigator|Flashlight", meta = (ClampMin = "1", ClampMax = "80", ForceUnits = "deg")) float FlashlightInnerCone = 9.f;
	/** Half-angle at which the beam has faded to nothing. */
	UPROPERTY(EditAnywhere, Category = "Investigator|Flashlight", meta = (ClampMin = "1", ClampMax = "80", ForceUnits = "deg")) float FlashlightOuterCone = 24.f;
	UPROPERTY(EditAnywhere, Category = "Investigator") float LookSensitivity = 1.0f;

	UAMCaseSubsystem* GetCase() const;

	// Console commands for claims and figures until the case board UI exists (Phase 2). Type them with the ~ console.
	UFUNCTION(Exec) void AMShots(int32 Count);
	UFUNCTION(Exec) void AMWeapon(const FString& Key);
	UFUNCTION(Exec) void AMFirst(const FString& ShooterKey);
	UFUNCTION(Exec) void AMStatement(const FString& Verdict);
	UFUNCTION(Exec) void AMFigure(int32 Number, const FString& Identity, const FString& Posture);
	UFUNCTION(Exec) void AMAngles(float VerticalDeg, float HorizontalDeg);
	UFUNCTION(Exec) void AMAssisted(bool bOn);
	UFUNCTION(Exec) void AMTruth(bool bOn);

private:
	/** Copies the speeds and flashlight settings above to the components that use them. */
	void ApplyTuning();
	void BuildInput();
	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);
	void FastOn();
	void FastOff();
	void ToggleCrouch();
	void ToggleFlashlight();
	void Inspect();
	void ToolDocument();
	void ToolMeasure();
	void ToolLead();
	void ToolCopper();
	void ToolRod();
	void ToolRecover();
	void ToolString();
	void ToolExclude();
	void ToolCall();
	void ToolExamine();
	void ToolMakeSafe();
	void ToolCollect();
	void ToolLab();
	void ToolFigure();
	void ToggleReport();
	void Submit();
	bool RequireSelected() const;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;
};
