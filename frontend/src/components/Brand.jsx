import React from "react";

export default function Brand({ compact = false }) {

    return (
        <div className={`brand ${compact ? "brand-compact" : ""}`}>

            <div className="brand-icon">

                <svg
                    width="42"
                    height="42"
                    viewBox="0 0 48 48"
                    fill="none"
                    aria-hidden="true"
                >

                    <defs>
                        <linearGradient
                            id="brand-gradient"
                            x1="0"
                            y1="0"
                            x2="48"
                            y2="48"
                            gradientUnits="userSpaceOnUse"
                        >
                            <stop stopColor="#5EEAD4" />
                            <stop offset="1" stopColor="#0891B2" />
                        </linearGradient>
                    </defs>

                    <path
                        d="M24 4L42 14V34L24 44L6 34V14L24 4Z"
                        stroke="url(#brand-gradient)"
                        strokeWidth="2.4"
                        strokeLinejoin="round"
                    />

                    <ellipse
                        cx="24"
                        cy="17"
                        rx="9"
                        ry="4"
                        stroke="#5EEAD4"
                        strokeWidth="2"
                    />

                    <path
                        d="M15 17V29C15 34 33 34 33 29V17"
                        stroke="#5EEAD4"
                        strokeWidth="2"
                    />

                    <path
                        d="M15 23C15 28 33 28 33 23"
                        stroke="#5EEAD4"
                        strokeWidth="2"
                    />

                    <circle
                        cx="37"
                        cy="10"
                        r="3"
                        fill="#5EEAD4"
                    />

                </svg>

            </div>

            {!compact && (
                <div className="brand-text">

                    <span className="brand-name">
                        QueryMind <span>AI</span>
                    </span>

                    <span className="brand-subtitle">
                        DATABASE INTELLIGENCE
                    </span>

                </div>
            )}

        </div>
    );
}