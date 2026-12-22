export const MIN_PASSWORD_LENGTH = 8;

export const MAX_PASSWORD_LENGTH = 128;


// =========================================
// SPECIAL CHARACTER VALIDATION
// =========================================

function isSpecialCharacter(character) {

    const code = character.codePointAt(0);

    return (
        (code >= 33 && code <= 47) ||
        (code >= 58 && code <= 64) ||
        (code >= 91 && code <= 96) ||
        (code >= 123 && code <= 126)
    );
}


// =========================================
// PASSWORD REQUIREMENTS
// =========================================

export function getPasswordRequirements(password = "") {

    const characters = Array.from(password);

    return [
        {
            id: "length",
            label: "8–128 characters",
            met:
                characters.length >= MIN_PASSWORD_LENGTH &&
                characters.length <= MAX_PASSWORD_LENGTH
        },
        {
            id: "uppercase",
            label: "At least one uppercase letter (A–Z)",
            met: /[A-Z]/.test(password)
        },
        {
            id: "lowercase",
            label: "At least one lowercase letter (a–z)",
            met: /[a-z]/.test(password)
        },
        {
            id: "number",
            label: "At least one number (0–9)",
            met: /[0-9]/.test(password)
        },
        {
            id: "special",
            label: "At least one special character",
            met: characters.some(isSpecialCharacter)
        }
    ];
}


// =========================================
// FINAL PASSWORD VALIDATION
// =========================================

export function isValidPassword(password = "") {

    return getPasswordRequirements(password).every(
        requirement => requirement.met
    );
}


// =========================================
// PASSWORD VALIDATION ERROR
// =========================================

export function getPasswordError(password = "") {

    const unmetRequirement =
        getPasswordRequirements(password).find(
            requirement => !requirement.met
        );

    if (!unmetRequirement) {
        return "";
    }

    return `Password requirement not met: ${unmetRequirement.label}.`;
}