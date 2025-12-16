from channels.generic.websocket import AsyncJsonWebsocketConsumer


class CourseConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.course_id = self.scope["url_route"]["kwargs"]["course_id"]
        self.group_name = f"course_{self.course_id}"

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def lecture_created(self, event):
        await self.send_json({
            "type": "lecture_created",
            "lecture": event["lecture"],
        })

    async def lecture_starting_reminder(self, event):
        await self.send_json({
            "type": "lecture_starting_soon",
            "lecture": event["lecture"],
            "minutes": event["minutes"]
        })
