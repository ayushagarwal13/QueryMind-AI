import React from "react";

import {
    Circle,
    CheckCircle2,
    ShieldCheck
} from "lucide-react";

import {
    getPasswordRequirements
} from "../lib/passwordValidation.js";


export default function PasswordRequirements({
    password = ""
}) {

    const requirements =
        getPasswordRequirements(password);

    const completed = requirements.filter(
        requirement => requirement.met
    ).length;

    const total = requirements.length;

    const allCompleted = completed === total;

    const progress = (completed / total) * 100;

    const progressColor = allCompleted
        ? "#22c55e"
        : completed >= 3
            ? "#f59e0b"
            : "#64748b";


    return (

        <div
            style={{
                marginTop: "12px",
                padding: "13px",
                borderRadius: "10px",
                background: "rgba(148,163,184,0.04)",
                border: "1px solid rgba(148,163,184,0.12)"
            }}
        >

            {/* REQUIREMENTS HEADER */}

            <div
                style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "8px",
                    marginBottom: "10px"
                }}
            >

                <div
                    style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "7px",
                        color: "#cbd5e1",
                        fontSize: "12px",
                        fontWeight: 600
                    }}
                >

                    <ShieldCheck size={15} />

                    Password requirements

                </div>

                <span
                    aria-live="polite"
                    style={{
                        fontSize: "11px",
                        color: progressColor,
                        fontWeight: 600
                    }}
                >

                    {completed}/{total} completed

                </span>

            </div>


            {/* COMPLETION PROGRESS BAR */}

            <div
                role="progressbar"
                aria-label="Password requirements completed"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={progress}
                style={{
                    height: "4px",
                    width: "100%",
                    borderRadius: "10px",
                    background: "rgba(148,163,184,0.12)",
                    overflow: "hidden",
                    marginBottom: "12px"
                }}
            >

                <div
                    style={{
                        width: `${progress}%`,
                        height: "100%",
                        background: progressColor,
                        borderRadius: "10px",
                        transition: "width 0.25s ease, background 0.25s ease"
                    }}
                />

            </div>


            {/* INDIVIDUAL REQUIREMENTS */}

            <div
                style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: "7px"
                }}
            >

                {requirements.map(requirement => (

                    <div
                        key={requirement.id}
                        style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "8px",
                            fontSize: "11px",
                            lineHeight: 1.5,
                            color: requirement.met
                                ? "#22c55e"
                                : "#94a3b8",
                            transition: "color 0.2s ease"
                        }}
                    >

                        {requirement.met
                            ? (
                                <CheckCircle2
                                    size={13}
                                    style={{ flexShrink: 0 }}
                                    aria-hidden="true"
                                />
                            )
                            : (
                                <Circle
                                    size={13}
                                    style={{ flexShrink: 0 }}
                                    aria-hidden="true"
                                />
                            )
                        }

                        <span
                            aria-label={
                                `${requirement.label}: ${
                                    requirement.met
                                        ? "met"
                                        : "not met"
                                }`
                            }
                        >
                            {requirement.label}
                        </span>

                    </div>

                ))}

            </div>


            {/* SUCCESS MESSAGE */}

            {allCompleted && (

                <div
                    role="status"
                    style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "7px",
                        color: "#22c55e",
                        fontSize: "11px",
                        fontWeight: 600,
                        marginTop: "11px"
                    }}
                >

                    <CheckCircle2 size={14} />

                    All password requirements satisfied.

                </div>

            )}

        </div>

    );
}