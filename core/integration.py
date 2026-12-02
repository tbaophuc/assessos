"""Strict entry point for already aligned B output."""
from core.answer_detection import recognize_answers, validate_template
from core.errors import OMRValidationError
from core.input_adapter import prepare_omr_input
from core.validation import validate_aligned_image, validate_template_metadata


def recognize_aligned_sheet(aligned_image, image, image_mode, template,
                            recognition_config, *, alignment_ok,
                            template_id, template_version, preprocessing_config=None):
    """Use caller-verified alignment and template metadata; never guess orientation."""
    if alignment_ok is not True:
        raise OMRValidationError('ALIGNMENT_FAILED', 'Alignment must be confirmed by the caller.')
    validate_template(template)
    validate_template_metadata(template, template_id, template_version)
    validate_aligned_image(aligned_image, template)
    binary = prepare_omr_input(image, image_mode, template,
                               preprocessing_config=preprocessing_config)
    return recognize_answers(binary, template, recognition_config,
                             template_id=template_id, template_version=template_version)
