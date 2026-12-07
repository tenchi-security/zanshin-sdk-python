from __future__ import annotations

from typing import Dict, Iterator, Optional, Union
from uuid import UUID

from zanshinsdk.common.enums import SortOrder
from zanshinsdk.common.validators import validate_class, validate_int, validate_uuid


class _QuestionnaireEndpoints:
    def get_assessment_grade(
        self, organization_id: Union[UUID, str], assessment_id: Union[UUID, str]
    ) -> Dict:
        """Get the grade of an assessment."""
        return self._request_json(
            "GET", self._assessment_path(organization_id, assessment_id, "/grade")
        )

    def get_assessment_question_summary(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        """Generate a summary of an assessment question's answer."""
        return self._request_json(
            "POST",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}/summary",
            ),
            body=self._body_or_empty(body, required=True),
        )

    ###################################################
    # Questionnaires
    ###################################################

    def _get_questionnaires_page(
        self,
        organization_id: Union[UUID, str],
        order: Optional[str] = None,
        sort: Optional[SortOrder] = None,
        name: Optional[str] = None,
        status: Optional[str] = None,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        params = self._page_params(cursor=cursor, size=size)
        if order:
            params["order"] = validate_class(order, str)
        if sort:
            params["sort"] = validate_class(sort, SortOrder).value
        if name:
            params["name"] = validate_class(name, str)
        if status:
            params["status"] = validate_class(status, str)
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires",
            params=params,
        )

    def iter_questionnaires(
        self,
        organization_id: Union[UUID, str],
        order: Optional[str] = None,
        sort: Optional[SortOrder] = None,
        name: Optional[str] = None,
        status: Optional[str] = None,
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_questionnaires_page,
            organization_id=organization_id,
            order=order,
            sort=sort,
            name=name,
            status=status,
            size=size,
        )

    def create_questionnaire(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires",
            body=self._body_or_empty(body, required=True),
        )

    def get_questionnaire(
        self, organization_id: Union[UUID, str], questionnaire_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/{validate_uuid(questionnaire_id)}",
        )

    def update_questionnaire(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "PUT",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/{validate_uuid(questionnaire_id)}",
            body=self._body_or_empty(body, required=True),
        )

    def publish_questionnaire(
        self, organization_id: Union[UUID, str], questionnaire_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/{validate_uuid(questionnaire_id)}/publish",
        )

    def send_questionnaire(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/{validate_uuid(questionnaire_id)}/send",
            body=self._body_or_empty(body, required=True),
        )

    def update_questionnaire_status(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/{validate_uuid(questionnaire_id)}/status",
            body=self._body_or_empty(body, required=True),
        )

    def _questionnaire_path(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        suffix: str,
    ) -> str:
        return (
            f"/organizations/{validate_uuid(organization_id)}/questionnaires/"
            f"{validate_uuid(questionnaire_id)}{suffix}"
        )

    def _get_questionnaire_elements_page(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._questionnaire_path(organization_id, questionnaire_id, "/elements"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_questionnaire_elements(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_questionnaire_elements_page,
            organization_id=organization_id,
            questionnaire_id=questionnaire_id,
            size=size,
        )

    def create_questionnaire_element(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._questionnaire_path(organization_id, questionnaire_id, "/elements"),
            body=self._body_or_empty(body, required=True),
        )

    def get_questionnaire_element(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        element_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "GET",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/elements/{validate_uuid(element_id)}",
            ),
        )

    def update_questionnaire_element(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        element_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "PUT",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/elements/{validate_uuid(element_id)}",
            ),
            body=self._body_or_empty(body, required=True),
        )

    def delete_questionnaire_element(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        element_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "DELETE",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/elements/{validate_uuid(element_id)}",
            ),
        )

    def _get_questionnaire_schedules_page(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._questionnaire_path(organization_id, questionnaire_id, "/schedules"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_questionnaire_schedules(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_questionnaire_schedules_page,
            organization_id=organization_id,
            questionnaire_id=questionnaire_id,
            size=size,
        )

    def create_questionnaire_schedule(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._questionnaire_path(organization_id, questionnaire_id, "/schedules"),
            body=self._body_or_empty(body, required=True),
        )

    def get_questionnaire_schedule(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_schedule_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "GET",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/schedules/{validate_uuid(questionnaire_schedule_id)}",
            ),
        )

    def update_questionnaire_schedule(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_schedule_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "PUT",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/schedules/{validate_uuid(questionnaire_schedule_id)}",
            ),
            body=self._body_or_empty(body, required=True),
        )

    def delete_questionnaire_schedule(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_schedule_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "DELETE",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/schedules/{validate_uuid(questionnaire_schedule_id)}",
            ),
        )

    def _get_questionnaire_versions_page(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._questionnaire_path(organization_id, questionnaire_id, "/versions"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_questionnaire_versions(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_questionnaire_versions_page,
            organization_id=organization_id,
            questionnaire_id=questionnaire_id,
            size=size,
        )

    def get_questionnaire_version(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_version: int,
    ) -> Dict:
        validate_int(questionnaire_version, min_value=1, required=True)
        return self._request_json(
            "GET",
            self._questionnaire_path(
                organization_id, questionnaire_id, f"/versions/{questionnaire_version}"
            ),
        )

    def clone_questionnaire(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_version: int,
    ) -> Dict:
        validate_int(questionnaire_version, min_value=1, required=True)
        return self._request_json(
            "POST",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/versions/{questionnaire_version}/clone",
            ),
        )

    def _get_questionnaire_version_elements_page(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_version: int,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        validate_int(questionnaire_version, min_value=1, required=True)
        return self._request_json(
            "GET",
            self._questionnaire_path(
                organization_id,
                questionnaire_id,
                f"/versions/{questionnaire_version}/elements",
            ),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_questionnaire_version_elements(
        self,
        organization_id: Union[UUID, str],
        questionnaire_id: Union[UUID, str],
        questionnaire_version: int,
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_questionnaire_version_elements_page,
            organization_id=organization_id,
            questionnaire_id=questionnaire_id,
            questionnaire_version=questionnaire_version,
            size=size,
        )

    ###################################################
    # Questionnaire Assessments
    ###################################################

    def _assessment_path(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        suffix: str,
    ) -> str:
        return (
            f"/organizations/{validate_uuid(organization_id)}/assessments/"
            f"{validate_uuid(assessment_id)}{suffix}"
        )

    def _get_assessments_page(
        self,
        organization_id: Union[UUID, str],
        body: Optional[Dict] = None,
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/assessments",
            params=self._page_params(cursor=cursor, size=size),
            body=self._body_or_empty(body),
        )

    def iter_assessments(
        self,
        organization_id: Union[UUID, str],
        body: Optional[Dict] = None,
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_assessments_page,
            organization_id=organization_id,
            body=body,
            size=size,
        )

    def get_assessment(
        self, organization_id: Union[UUID, str], assessment_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET", self._assessment_path(organization_id, assessment_id, "")
        )

    def update_assessment_status(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._assessment_path(organization_id, assessment_id, "/status"),
            body=self._body_or_empty(body, required=True),
        )

    def get_assessment_history(
        self, organization_id: Union[UUID, str], assessment_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET", self._assessment_path(organization_id, assessment_id, "/history")
        )

    def get_assessment_question_history(
        self, organization_id: Union[UUID, str], assessment_id: Union[UUID, str]
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(organization_id, assessment_id, "/history/questions"),
        )

    def _get_assessment_elements_page(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(organization_id, assessment_id, "/elements"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_assessment_elements(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_assessment_elements_page,
            organization_id=organization_id,
            assessment_id=assessment_id,
            size=size,
        )

    def get_assessment_element(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        element_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(
                organization_id, assessment_id, f"/elements/{validate_uuid(element_id)}"
            ),
        )

    def _get_assessment_questions_page(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(organization_id, assessment_id, "/questions"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_assessment_questions(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_assessment_questions_page,
            organization_id=organization_id,
            assessment_id=assessment_id,
            size=size,
        )

    def get_assessment_question(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}",
            ),
        )

    def create_assessment_answer(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}/answers",
            ),
            body=self._body_or_empty(body, required=True),
        )

    def update_assessment_answer_status(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}/answers/status",
            ),
            body=self._body_or_empty(body, required=True),
        )

    def _get_assessment_question_comments_page(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}/comments",
            ),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_assessment_question_comments(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_assessment_question_comments_page,
            organization_id=organization_id,
            assessment_id=assessment_id,
            question_id=question_id,
            size=size,
        )

    def create_assessment_question_comment(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        question_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._assessment_path(
                organization_id,
                assessment_id,
                f"/questions/{validate_uuid(question_id)}/comments",
            ),
            body=self._body_or_empty(body, required=True),
        )

    def _get_assessment_comments_page(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        cursor: Optional[str] = None,
        size: int = 1000,
    ) -> Dict:
        return self._request_json(
            "GET",
            self._assessment_path(organization_id, assessment_id, "/comments"),
            params=self._page_params(cursor=cursor, size=size),
        )

    def iter_assessment_comments(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        size: int = 1000,
    ) -> Iterator[Dict]:
        return self._paginate(
            self._get_assessment_comments_page,
            organization_id=organization_id,
            assessment_id=assessment_id,
            size=size,
        )

    def create_assessment_comment(
        self,
        organization_id: Union[UUID, str],
        assessment_id: Union[UUID, str],
        body: Dict,
    ) -> Dict:
        return self._request_json(
            "POST",
            self._assessment_path(organization_id, assessment_id, "/comments"),
            body=self._body_or_empty(body, required=True),
        )

    def get_assessment_dashboard(
        self, organization_id: Union[UUID, str], body: Dict
    ) -> Dict:
        return self._request_json(
            "POST",
            f"/organizations/{validate_uuid(organization_id)}/summary/assessments",
            body=self._body_or_empty(body, required=True),
        )
